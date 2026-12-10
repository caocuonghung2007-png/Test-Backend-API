from fastapi import Depends
from sqlalchemy.orm import Session

from test.backend.app.models.user import User
from test.backend.app.repositories.user_repository import get_username_db
from test.backend.app.repositories.user_repository import register_user_db

def get_username(name: str, session: Session):
    return get_username_db(name, session)

def register_user(user: User, session: Session):
    return register_user_db(user, session)