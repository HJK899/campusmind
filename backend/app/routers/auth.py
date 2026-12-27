from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import LoginIn, RegisterIn
from ..services import auth_service

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    return auth_service.register(db, data)


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    return auth_service.login(db, data)