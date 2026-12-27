from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..schemas import WrongQIn
from ..services import wrongq_service

router = APIRouter(prefix="/api/wrong-questions", tags=["错题本"])


@router.get("")
def list_wrong(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return wrongq_service.list_wrong(db, user.id)


@router.post("")
def create_wrong(data: WrongQIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return wrongq_service.create(db, user, data)


@router.post("/{qid}/analyze")
async def analyze_wrong(qid: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return await wrongq_service.analyze(db, user, qid)