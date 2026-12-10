from datetime import datetime, timezone
from fastapi import APIRouter, Cookie, Depends, Header, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from test.backend.app.core.database import get_db
from test.backend.app.models.revoked_token import RevokedToken
from test.backend.app.core.security import decode_token

router = APIRouter()


@router.post("/logout")
def logout(
    response: Response,
    authorization: str | None = Header(default=None),
    refresh_token: str | None = Cookie(default=None),
    session: Session = Depends(get_db),
):
    access_token = (
        authorization.removeprefix("Bearer ").strip()
        if authorization and authorization.startswith("Bearer ")
        else None
    )

    for token in (access_token, refresh_token):
        if not token:
            continue

        payload = decode_token(token)
        if not payload:
            continue

        exists = session.scalar(
            select(RevokedToken).where(RevokedToken.token == token)
        )
        if not exists:
            session.add(
                RevokedToken(
                    token=token,
                    expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
                )
            )

    session.commit()
    response.delete_cookie(key="refresh_token", path="/", httponly=True, samesite="lax", secure=True)
    return {"message": "Logout is success!"}