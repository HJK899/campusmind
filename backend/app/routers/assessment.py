from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..schemas import AssessmentGenerateIn, AssessmentSubmitIn
from ..services import assessment_service

router = APIRouter(prefix="/api/assessment", tags=["测评"])


@router.post("/generate")
def generate(data: AssessmentGenerateIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return assessment_service.generate(db, user, data)


@router.post("/submit")
def submit(data: AssessmentSubmitIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return assessment_service.submit(db, user, data)