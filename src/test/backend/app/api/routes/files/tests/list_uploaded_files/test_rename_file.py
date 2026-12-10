import uuid
from types import SimpleNamespace
import pytest
from fastapi import HTTPException

from test.backend.app.api.routes.files import files as files_router

class TestRenameFile:
    def test_success(self, mock_db, current_user):
        file_id = uuid.uuid4()
        file_obj = SimpleNamespace(id=file_id, original_name="old.txt")
        mock_db.scalar.return_value = file_obj
        payload = SimpleNamespace(name="  new_name.txt  ")

        result = files_router.rename_file(
            file_id=file_id, payload=payload, db=mock_db, current_user=current_user
        )

        assert file_obj.original_name == "new_name.txt"
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once_with(file_obj)
        assert result == {"id": file_id, "name": "new_name.txt"}

    def test_blank_name_raises_400(self, mock_db, current_user):
        payload = SimpleNamespace(name="   ")

        with pytest.raises(HTTPException) as exc:
            files_router.rename_file(
                file_id=uuid.uuid4(),
                payload=payload,
                db=mock_db,
                current_user=current_user,
            )

        assert exc.value.status_code == 400
        assert exc.value.detail == "Tên file không được để trống"
        mock_db.scalar.assert_not_called()

    def test_file_not_found_raises_404(self, mock_db, current_user):
        mock_db.scalar.return_value = None
        payload = SimpleNamespace(name="valid.txt")

        with pytest.raises(HTTPException) as exc:
            files_router.rename_file(
                file_id=uuid.uuid4(),
                payload=payload,
                db=mock_db,
                current_user=current_user,
            )

        assert exc.value.status_code == 404
        assert exc.value.detail == "File not found"