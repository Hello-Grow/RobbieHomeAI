import secrets
from fastapi import Header, HTTPException, status
from passlib.context import CryptContext
from ..config import get_settings

# PBKDF2-SHA256 is salted and deliberately slow, without bcrypt's 72-byte input limit.
password_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def new_device_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return password_context.hash(token)


def verify_token(token: str, token_hash: str) -> bool:
    return password_context.verify(token, token_hash)


def require_api_key(x_api_key: str | None = Header(default=None)):
    if not x_api_key or not secrets.compare_digest(x_api_key, get_settings().api_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
