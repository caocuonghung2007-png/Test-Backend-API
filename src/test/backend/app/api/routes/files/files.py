from fastapi import APIRouter, Depends, Query
from fastapi.exceptions import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import math
import uuid
from botocore.exceptions import ClientError
import filetype

from test.backend.app.schema.presign_request import PresignRequest
from test.backend.app.core.database import get_db
from test.backend.app.api.deps import get_current_user
from test.backend.app.models.file import File
from test.backend.app.core.storage import create_presigned_upload_url, inspect_uploaded_object, delete_from_storage, create_presigned_view_url
from test.backend.app.core.storage import s3_client, BUCKET_NAME
from test.backend.app.schema.rename_file_request import RenameFileRequest


router = APIRouter()

router = APIRouter(prefix="/files")
ALLOWED_TYPES = {"image/jpeg", "image/png", "application/pdf", "text/plain"}
MAX_SIZE = 10 * 1024 * 1024

@router.post("/presign")
def request_upload_url(
    payload: PresignRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    if payload.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Format not supported")
    if payload.size_bytes <= 0 or payload.size_bytes > MAX_SIZE:
        raise HTTPException(status_code=400, detail="File size is invalid")

    storage_key = f"users/{current_user.id}/{uuid.uuid4()}_{payload.filename}"
    db_file = File(
        user_id=current_user.id,
        original_name=payload.filename,
        storage_key=storage_key,
        content_type=payload.content_type,
        size_bytes=payload.size_bytes,
        status="PENDING"
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    upload_url = create_presigned_upload_url(storage_key, payload.content_type, expires_in=300)
    return {"file_id": db_file.id, "upload_url": upload_url}

@router.post("/{file_id}/confirm")
def confirm_upload(
    file_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    db_file = (
        db.query(File)
        .filter(
            File.id == file_id,
            File.user_id == current_user.id,
            File.status == "PENDING"
        )
        .first()
    )
    if not db_file:
        raise HTTPException(status_code=404, detail="Phiên upload không tồn tại")

    try:
        actual_size, header_bytes = inspect_uploaded_object(db_file.storage_key)
    except ClientError:
        db.delete(db_file)
        db.commit()
        raise HTTPException(status_code=400, detail="File chưa được tải lên storage")

    kind = filetype.guess(header_bytes)
    real_mime = kind.mime if kind else None

    if actual_size > MAX_SIZE or real_mime not in ALLOWED_TYPES:
        delete_from_storage(db_file.storage_key)
        db.delete(db_file)
        db.commit()
        raise HTTPException(status_code=400, detail="File vi phạm dung lượng hoặc sai định dạng gốc")

    db_file.size_bytes = actual_size
    db_file.content_type = real_mime
    db_file.status = "COMPLETED"
    db.commit()
    return {"id": db_file.id, "name": db_file.original_name}

@router.get("/")
def list_my_files(
    page: int = Query(1, ge=1),
    limit: int = Query(2, ge=1, le=50),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    offset = (page - 1) * limit
    filters = [File.user_id == current_user.id]
    if search and search.strip():
        filters.append(File.original_name.ilike(f"%{search.strip()}%"))

    total = db.scalar(select(func.count()).select_from(File).where(*filters))
    files = db.scalars(
        select(File)
        .where(*filters)
        .order_by(File.created_at.desc(), File.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return {
        "items": [{"id": f.id, "name": f.original_name, "type": f.content_type} for f in files],
        "page": page,
        "total_pages": math.ceil(total / limit) if total else 1,
    }

@router.get("/{file_id}/view")
async def get_file_view_url(
    file_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    file = db.scalar(
        select(File).where(
            File.id == file_id,
            File.user_id == current_user.id,
        )
    )
    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    url = s3_client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": BUCKET_NAME,
            "Key": file.storage_key,
            "ResponseContentDisposition": "inline",
        },
        ExpiresIn=300,
    )
    return {"url": url}

@router.get("/files")
async def list_uploaded_files(
    page: int = Query(1, ge=1),
    limit: int = Query(2, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    offset = (page - 1) * limit

    total = await db.scalar(
        select(func.count())
        .select_from(File)
        .where(File.user_id == current_user.id)
    )
    result = await db.execute(
        select(File)
        .where(File.user_id == current_user.id)
        .order_by(File.created_at.desc(), File.id.desc())
        .limit(limit)
        .offset(offset)
    )
    files = result.scalars().all()

    items = [
        {
            "id": str(f.id),
            "original_name": f.original_name,
            "size_bytes": f.size_bytes,
            "created_at": f.created_at.isoformat(),
            "download_url": s3_client.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": BUCKET_NAME,
                    "Key": f.object_key,
                    "ResponseContentDisposition": f'attachment; filename="{f.original_name}"',
                },
                ExpiresIn=300,
            ),
        }
        for f in files
    ]

    return {
        "items": items,
        "meta": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": math.ceil(total / limit) if total else 0,
        },
    }

@router.patch("/{file_id}")
def rename_file(
    file_id: uuid.UUID,
    payload: RenameFileRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    new_name = payload.name.strip()
    if not new_name:
        raise HTTPException(status_code=400, detail="Tên file không được để trống")

    file = db.scalar(
        select(File).where(
            File.id == file_id,
            File.user_id == current_user.id,
        )
    )
    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    file.original_name = new_name
    db.commit()
    db.refresh(file)
    return {"id": file.id, "name": file.original_name}

@router.delete("/{file_id}")
def delete_file(
    file_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    file = db.scalar(
        select(File).where(
            File.id == file_id,
            File.user_id == current_user.id,
        )
    )
    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    try:
        s3_client.delete_object(Bucket=BUCKET_NAME, Key=file.storage_key)
    except ClientError:
        raise HTTPException(status_code=502, detail="Không thể xóa file trên storage")

    db.delete(file)
    db.commit()
    return {"detail": "Deleted"}