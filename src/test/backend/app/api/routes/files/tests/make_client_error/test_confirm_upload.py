import uuid
from types import SimpleNamespace
from unittest.mock import patch
from botocore.exceptions import ClientError
import pytest
from fastapi import HTTPException

from test.backend.app.api.routes.files import files as files_router

def make_client_error(code: str = "404") -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": "Storage error"}}, "Operation")

class TestConfirmUpload:
    def test_success(self, mock_db, current_user):
        file_id = uuid.uuid4()
        db_file = SimpleNamespace(
            id=file_id,
            original_name="photo.jpg",
            storage_key="users/1/photo.jpg",
            size_bytes=500,
            content_type="image/jpeg",
            status="PENDING",
        )
        mock_db.query.return_value.filter.return_value.first.return_value = db_file

        with (
            patch.object(
                files_router,
                "inspect_uploaded_object",
                return_value=(2048, b"\xff\xd8\xff\xe0"),
            ),
            patch.object(
                files_router.filetype,
                "guess",
                return_value=SimpleNamespace(mime="image/jpeg"),
            ),
        ):
            result = files_router.confirm_upload(
                file_id=file_id, db=mock_db, current_user=current_user
            )

        assert db_file.size_bytes == 2048
        assert db_file.content_type == "image/jpeg"
        assert db_file.status == "COMPLETED"
        mock_db.commit.assert_called_once()
        assert result == {"id": file_id, "name": "photo.jpg"}

    def test_file_not_found_raises_404(self, mock_db, current_user):
        mock_db.query.return_value.filter.return_value.first.return_value = None

        with pytest.raises(HTTPException) as exc:
            files_router.confirm_upload(
                file_id=uuid.uuid4(), db=mock_db, current_user=current_user
            )

        assert exc.value.status_code == 404
        assert exc.value.detail == "Phiên upload không tồn tại"

    def test_missing_on_storage_deletes_record_and_raises_400(
        self, mock_db, current_user
    ):
        db_file = SimpleNamespace(id=uuid.uuid4(), storage_key="users/1/missing.png")
        mock_db.query.return_value.filter.return_value.first.return_value = db_file

        with patch.object(
            files_router,
            "inspect_uploaded_object",
            side_effect=make_client_error(),
        ):
            with pytest.raises(HTTPException) as exc:
                files_router.confirm_upload(
                    file_id=db_file.id, db=mock_db, current_user=current_user
                )

        assert exc.value.status_code == 400
        assert exc.value.detail == "File chưa được tải lên storage"
        mock_db.delete.assert_called_once_with(db_file)
        mock_db.commit.assert_called_once()

    def test_oversized_or_invalid_mime_cleans_up_and_raises_400(
        self, mock_db, current_user
    ):
        db_file = SimpleNamespace(id=uuid.uuid4(), storage_key="users/1/fake.png")
        mock_db.query.return_value.filter.return_value.first.return_value = db_file

        with (
            patch.object(
                files_router,
                "inspect_uploaded_object",
                return_value=(files_router.MAX_SIZE + 10, b"MZ\x90\x00"),
            ),
            patch.object(files_router.filetype, "guess", return_value=None),
            patch.object(files_router, "delete_from_storage") as mock_delete_storage,
        ):
            with pytest.raises(HTTPException) as exc:
                files_router.confirm_upload(
                    file_id=db_file.id, db=mock_db, current_user=current_user
                )

        assert exc.value.status_code == 400
        assert exc.value.detail == "File vi phạm dung lượng hoặc sai định dạng gốc"
        mock_delete_storage.assert_called_once_with("users/1/fake.png")
        mock_db.delete.assert_called_once_with(db_file)
        mock_db.commit.assert_called_once()