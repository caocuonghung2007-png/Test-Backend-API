import uuid
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi import HTTPException

from test.backend.app.api.routes.files import files as files_router

class TestGetFileViewUrl:
    @pytest.mark.asyncio
    async def test_success(self, mock_db, current_user):
        file_id = uuid.uuid4()
        mock_db.scalar.return_value = SimpleNamespace(
            id=file_id, storage_key="users/1/notes.txt"
        )

        with patch.object(
            files_router.s3_client,
            "generate_presigned_url",
            return_value="https://s3.example.com/view",
        ) as mock_gen_url:
            result = await files_router.get_file_view_url(
                file_id=file_id, db=mock_db, current_user=current_user
            )

        mock_gen_url.assert_called_once_with(
            "get_object",
            Params={
                "Bucket": files_router.BUCKET_NAME,
                "Key": "users/1/notes.txt",
                "ResponseContentDisposition": "inline",
            },
            ExpiresIn=300,
        )
        assert result == {"url": "https://s3.example.com/view"}

    @pytest.mark.asyncio
    async def test_file_not_found_raises_404(self, mock_db, current_user):
        mock_db.scalar.return_value = None

        with pytest.raises(HTTPException) as exc:
            await files_router.get_file_view_url(
                file_id=uuid.uuid4(), db=mock_db, current_user=current_user
            )

        assert exc.value.status_code == 404
        assert exc.value.detail == "File not found"