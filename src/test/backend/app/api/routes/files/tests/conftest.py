import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest

@pytest.fixture
def current_user():
    return SimpleNamespace(id=uuid.uuid4())


@pytest.fixture
def mock_db():
    return MagicMock()