from sqlalchemy.orm import Session
from sqlalchemy import select

from test.backend.app.models.revoked_token import RevokedToken
def get_revoked_refresh_token_db(refresh_token: str | None, session: Session):
    stmt = select(RevokedToken.token).where(RevokedToken.token == refresh_token)

    return session.scalar(stmt)