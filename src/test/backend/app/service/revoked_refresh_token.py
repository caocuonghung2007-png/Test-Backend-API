from sqlalchemy.orm import Session

from test.backend.app.repositories.revoked_token_repository import get_revoked_refresh_token_db

def get_revoked_refresh_token(refresh_token: str | None, session: Session):
    return get_revoked_refresh_token_db(refresh_token, session)