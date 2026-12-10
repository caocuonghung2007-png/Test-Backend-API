import uuid
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from test.backend.app.core.database import Base
from sqlalchemy.dialects.postgresql import UUID

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)  # Đổi thành Mapped[int] = mapped_column(Integer, primary_key=True) nếu id hiện tại là số tự tăng
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="user")