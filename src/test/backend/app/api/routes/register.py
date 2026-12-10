from fastapi import APIRouter, status, Depends
from fastapi.exceptions import HTTPException
from sqlalchemy.orm import Session
from test.backend.app.schema.register_request import RegisterRequest
from test.backend.app.models.user import User
from test.backend.app.core.security import hashPassword
from test.backend.app.service.user_service import get_username
from test.backend.app.service.user_service import register_user
from test.backend.app.core.database import get_db

router = APIRouter()

@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, session: Session = Depends(get_db)):
    if get_username(payload.username, session):
        raise HTTPException(status_code=400, detail="Username has existed")

    user = User(
        username=payload.username,
        hashed_password=hashPassword(payload.password),
        role=payload.role
    )

    register_user(user, session)
    
    return {"msg": "Register is completed"}
    