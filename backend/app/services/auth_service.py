"""认证服务：注册、登录、密码哈希（PBKDF2）、JWT 签发。"""
import datetime
import hashlib
import hmac
import os

import jwt
from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..models import User
from ..schemas import LoginIn, RegisterIn
from . import profile_service


def hash_password(password: str) -> str:
    salt = os.urandom(8).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000).hex()
    return f"pbkdf2_sha256$120000${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt, digest = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations)).hex()
        return hmac.compare_digest(calc, digest)
    except Exception:  # noqa: BLE001
        return False


def create_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=settings.JWT_EXPIRE_HOURS),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "nickname": user.nickname or user.username,
        "scene": user.scene,
        "goal": user.goal,
        "level": user.level,
    }


def register(db: Session, data: RegisterIn) -> dict:
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在，请直接登录")
    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        nickname=data.nickname or data.username,
        scene=data.scene,
        goal=data.goal,
        level=data.level,
    )
    db.add(user)
    db.flush()
    profile_service.get_or_create(db, user.id)
    db.commit()
    db.refresh(user)
    return {"token": create_token(user), "user": user_dict(user)}


def login(db: Session, data: LoginIn) -> dict:
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=400, detail="用户名或密码错误")
    return {"token": create_token(user), "user": user_dict(user)}