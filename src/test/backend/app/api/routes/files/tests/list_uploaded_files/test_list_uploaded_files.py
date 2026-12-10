import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from test.backend.app.api.routes.files import files as files_router

class TestListUploadedFiles:
    @pytest.mark.asyncio
    async def test_success(self, current_user):
        async_db = AsyncMock()
        created = datetime(2026, 12, 10, 9, 0, 0, tzinfo=timezone.utc)
        file_obj = SimpleNamespace(
            id=uuid.uuid4(),
            original_name="invoice.pdf",
            size_bytes=4096,
            created_at=created,
            object_key="users/1/invoice.pdf",
        )

        async_db.scalar.return_value = 3
        exec_result = MagicMock()
        exec_result.scalars.return_value.all.return_value = [file_obj]
        async_db.execute.return_value = exec_result

        with patch.object(
            files_router.s3_client,
            "generate_presigned_url",
            return_value="https://s3.example.com/download",
        ):
            result = await files_router.list_uploaded_files(
                page=1, limit=2, db=async_db, current_user=current_user
            )

        assert result == {
            "items": [
                {
                    "id": str(file_obj.id),
                    "original_name": "invoice.pdf",
                    "size_bytes": 4096,
                    "created_at": created.isoformat(),
                    "download_url": "https://s3.example.com/download",
                }
            ],
            "meta": {
                "page": 1,
                "limit": 2,
                "total": 3,
                "total_pages": 2,
            },
        }

    @pytest.mark.asyncio
    async def test_empty_returns_zero_total_pages(self, current_user):
        async_db = AsyncMock()
        async_db.scalar.return_value = 0
        exec_result = MagicMock()
        exec_result.scalars.return_value.all.return_value = []
        async_db.execute.return_value = exec_result

        result = await files_router.list_uploaded_files(
            page=1, limit=2, db=async_db, current_user=current_user
        )

        assert result == {
            "items": [],
            "meta": {"page": 1, "limit": 2, "total": 0, "total_pages": 0},
        }