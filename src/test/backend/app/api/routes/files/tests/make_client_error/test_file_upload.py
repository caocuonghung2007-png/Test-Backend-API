import uuid
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from fastapi import HTTPException

from test.backend.app.api.routes.files import files as files_router

class TestRequestUploadUrl:
    def test_success(self, mock_db, current_user):
        file_id = uuid.uuid4()
        payload = SimpleNamespace(
            filename="avatar.png",
            content_type="image/png",
            size_bytes=1024,
        )
        mock_db.refresh.side_effect = lambda obj: setattr(obj, "id", file_id)

        with patch.object(
            files_router,
            "create_presigned_upload_url",
            return_value="https://s3.example.com/upload",
        ) as mock_presign:
            result = files_router.request_upload_url(
                payload=payload, db=mock_db, current_user=current_user
            )

        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()
        mock_presign.assert_called_once()
        assert result == {
            "file_id": file_id,
            "upload_url": "https://s3.example.com/upload",
        }

    def test_invalid_content_type_raises_400(self, mock_db, current_user):
        payload = SimpleNamespace(
            filename="virus.exe",
            content_type="application/x-msdownload",
            size_bytes=1024,
        )

        with pytest.raises(HTTPException) as exc:
            files_router.request_upload_url(
                payload=payload, db=mock_db, current_user=current_user
            )

        assert exc.value.status_code == 400
        assert exc.value.detail == "Format not supported"
        mock_db.add.assert_not_called()

    @pytest.mark.parametrize("invalid_size", [0, -10, files_router.MAX_SIZE + 1])
    def test_invalid_file_size_raises_400(self, mock_db, current_user, invalid_size):
        payload = SimpleNamespace(
            filename="doc.pdf",
            content_type="application/pdf",
            size_bytes=invalid_size,
        )

        with pytest.raises(HTTPException) as exc:
            files_router.request_upload_url(
                payload=payload, db=mock_db, current_user=current_user
            )

        assert exc.value.status_code == 400
        assert exc.value.detail == "File size is invalid"
        mock_db.add.assert_not_called()