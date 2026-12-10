from fastapi import APIRouter, Depends, status, Response
from fastapi.exceptions import HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from test.backend.app.core.config import setting
from test.backend.app.core.security import create_access_token, create_refresh_token, verifyPassword
from test.backend.app.service.user_service import get_username
from test.backend.app.core.database import get_db

router = APIRouter()

@router.post("/login")
def login(response: Response, form_data: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_db)):
    user = get_username(form_data.username, session)

    if not user or not verifyPassword(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sai tài khoản hoặc mật khẩu",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_data = {"sub": user.username, "role": user.role}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True, #Đổi False lúc dev
        samesite="lax",
        max_age= setting.REFRESH_TOKEN_EXPRED_DAYS * 24 * 60 * 60,
        path="/",
    )

    return {"access_token": access_token, "token_type": "bearer"}
