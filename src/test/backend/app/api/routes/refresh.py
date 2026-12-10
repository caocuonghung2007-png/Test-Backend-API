from fastapi import APIRouter, Cookie, Depends
from fastapi.exceptions import HTTPException
from sqlalchemy.orm import Session

from test.backend.app.core.security import decode_token, create_access_token
from test.backend.app.service.user_service import get_username
from test.backend.app.core.database import get_db
from test.backend.app.service.revoked_refresh_token import get_revoked_refresh_token

router = APIRouter()

@router.post("/refresh")
def refresh_access_token(refresh_token: str | None = Cookie(default=None), session: Session = Depends(get_db)):
    payload = decode_token(refresh_token)
    
    if not refresh_token or (get_revoked_refresh_token(refresh_token, session)):
        raise HTTPException(status_code=401, detail="Refresh token is invalid")

    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Refresh token has expired or wrong format")

    username = payload.get("sub")
    user = get_username(username, session)
    if not user:
        raise HTTPException(status_code=401, detail="User is not existed")

    new_access_token = create_access_token({"sub": user.username, "role": user.role})
    return {"access_token": new_access_token, "token_type": "bearer"}