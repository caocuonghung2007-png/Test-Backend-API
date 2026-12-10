from datetime import datetime, timedelta, timezone
from pwdlib import PasswordHash
import jwt
from jwt.exceptions import InvalidTokenError

from test.backend.app.core.config import setting

pass_hash = PasswordHash.recommended()

def hashPassword(password) -> str:
    return pass_hash.hash(password)

def verifyPassword(current_pass : str, hash_pass: str) -> bool:
    return pass_hash.verify(current_pass, hash_pass)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=setting.ACCESS_TOKEN_EXPIRED_MINUTES
    )
    to_encode.update({
        "exp": expire,
        "type": "access"
    })

    return jwt.encode(to_encode, setting.SECRET_KEY, setting.ALGORITHM)

def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        days=setting.REFRESH_TOKEN_EXPRED_DAYS
    )
    to_encode.update({
        "exp": expire,
        "type": "refresh"
    })

    return jwt.encode(to_encode, setting.SECRET_KEY, setting.ALGORITHM)

def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, setting.SECRET_KEY, algorithms=[setting.ALGORITHM])
    except InvalidTokenError:
        return None