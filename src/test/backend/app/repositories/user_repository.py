from sqlalchemy import select
from sqlalchemy.orm import Session

from test.backend.app.models.user import User

def get_username_db(name:str,
                 session: Session):
    
    stmt = select(User).where(User.username == name)
    return session.scalar(stmt)

def register_user_db(user: User, session: Session):

    session.add(user)
    session.commit()
    session.refresh(user)
    return user