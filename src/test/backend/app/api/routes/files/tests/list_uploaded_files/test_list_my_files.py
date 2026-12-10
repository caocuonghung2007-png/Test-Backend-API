import uuid
from types import SimpleNamespace
from test.backend.app.api.routes.files import files as files_router

class TestListMyFiles:
    def test_pagination_and_search(self, mock_db, current_user):
        f1 = SimpleNamespace(id=uuid.uuid4(), original_name="report_1.pdf", content_type="application/pdf")
        f2 = SimpleNamespace(id=uuid.uuid4(), original_name="report_2.pdf", content_type="application/pdf")
        mock_db.scalar.return_value = 5
        mock_db.scalars.return_value.all.return_value = [f1, f2]

        result = files_router.list_my_files(
            page=1, limit=2, search="  report  ", db=mock_db, current_user=current_user
        )

        assert result == {
            "items": [
                {"id": f1.id, "name": "report_1.pdf", "type": "application/pdf"},
                {"id": f2.id, "name": "report_2.pdf", "type": "application/pdf"},
            ],
            "page": 1,
            "total_pages": 3,
        }

    def test_empty_result_returns_total_pages_1(self, mock_db, current_user):
        mock_db.scalar.return_value = 0
        mock_db.scalars.return_value.all.return_value = []

        result = files_router.list_my_files(
            page=1, limit=2, search=None, db=mock_db, current_user=current_user
        )

        assert result == {"items": [], "page": 1, "total_pages": 1}