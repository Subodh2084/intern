from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
import jwt
from sqlalchemy.orm import Session

from app.config import JWT_ALGORITHM, JWT_EXPIRE_MINUTES, JWT_SECRET
from app.database import get_db
from app.models import User


class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 210_000)
    return f"pbkdf2_sha256$210000${salt.hex()}${hashed.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        prefix, iterations, salt_hex, hash_hex = stored_hash.split("$", 3)
        if prefix != "pbkdf2_sha256":
            return False
        check = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(check, bytes.fromhex(hash_hex))
    except (ValueError, TypeError):
        return False


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=JWT_EXPIRE_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def user_to_dict(user: User):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
    }


def register_user(db: Session, name: str, email: str, password: str):
    clean_email = email.strip().lower()
    if db.query(User).filter(User.email == clean_email).first():
        raise AppError(409, "CONFLICT", "Email is already registered")

    user = User(
        name=name.strip(),
        email=clean_email,
        password_hash=hash_password(password),
        role="member",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {"token": create_access_token(user), "user": user_to_dict(user)}


def login_user(db: Session, email: str, password: str):
    clean_email = email.strip().lower()
    user = db.query(User).filter(User.email == clean_email).first()
    if not user or not verify_password(password, user.password_hash):
        raise AppError(401, "UNAUTHORIZED", "Invalid email or password")

    return {"token": create_access_token(user), "user": user_to_dict(user)}


def verify_token(token: str, db: Session) -> User:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise AppError(401, "UNAUTHORIZED", "Token has expired")
    except jwt.InvalidTokenError:
        raise AppError(401, "UNAUTHORIZED", "Invalid token")

    user_id = payload.get("sub")
    if not user_id:
        raise AppError(401, "UNAUTHORIZED", "Invalid token")

    user = db.get(User, user_id)
    if user is None:
        raise AppError(401, "UNAUTHORIZED", "User not found")
    return user


def get_user_from_header(authorization: str | None, db: Session) -> User:
    if not authorization:
        raise AppError(401, "UNAUTHORIZED", "Missing Authorization header")

    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise AppError(401, "UNAUTHORIZED", "Invalid Authorization header")

    return verify_token(parts[1].strip(), db)


def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    if token:
        return verify_token(token, db)
    return get_user_from_header(request.headers.get("authorization"), db)
