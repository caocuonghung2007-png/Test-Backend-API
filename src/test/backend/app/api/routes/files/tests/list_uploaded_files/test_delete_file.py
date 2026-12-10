import uuid
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from fastapi import HTTPException
from botocore.exceptions import ClientError

from test.backend.app.api.routes.files import files as files_router


def make_client_error(code: str = "404") -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": "Storage error"}}, "Operation")

class TestDeleteFile:
    def test_success(self, mock_db, current_user):
        file_id = uuid.uuid4()
        file_obj = SimpleNamespace(id=file_id, storage_key="users/1/del.txt")
        mock_db.scalar.return_value = file_obj

        with patch.object(files_router.s3_client, "delete_object") as mock_s3_del:
            result = files_router.delete_file(
                file_id=file_id, db=mock_db, current_user=current_user
            )

        mock_s3_del.assert_called_once_with(
            Bucket=files_router.BUCKET_NAME, Key="users/1/del.txt"
        )
        mock_db.delete.assert_called_once_with(file_obj)
        mock_db.commit.assert_called_once()
        assert result == {"detail": "Deleted"}

    def test_file_not_found_raises_404(self, mock_db, current_user):
        mock_db.scalar.return_value = None

        with pytest.raises(HTTPException) as exc:
            files_router.delete_file(
                file_id=uuid.uuid4(), db=mock_db, current_user=current_user
            )

        assert exc.value.status_code == 404
        assert exc.value.detail == "File not found"

    def test_storage_error_raises_502(self, mock_db, current_user):
        file_obj = SimpleNamespace(id=uuid.uuid4(), storage_key="users/1/fail.txt")
        mock_db.scalar.return_value = file_obj

        with patch.object(
            files_router.s3_client,
            "delete_object",
            side_effect=make_client_error("500"),
        ):
            with pytest.raises(HTTPException) as exc:
                files_router.delete_file(
                    file_id=file_obj.id, db=mock_db, current_user=current_user
                )

        assert exc.value.status_code == 502
        assert exc.value.detail == "Không thể xóa file trên storage"
        mock_db.delete.assert_not_called()
        mock_db.commit.assert_not_called()