from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..schemas import InterviewEvalIn, InterviewStartIn
from ..services import interview_service

router = APIRouter(prefix="/api/interview", tags=["模拟面试"])


@router.get("/directions")
def directions(user=Depends(get_current_user)):
    return interview_service.directions()


@router.post("/start")
async def start(data: InterviewStartIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return await interview_service.start(db, user, data)


@router.post("/evaluate")
async def evaluate(data: InterviewEvalIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return await interview_service.evaluate(db, user, data)