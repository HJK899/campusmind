from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..services import dashboard_service

router = APIRouter(prefix="/api/dashboard", tags=["数据看板"])


@router.get("/summary")
def summary(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return dashboard_service.summary(db, user)