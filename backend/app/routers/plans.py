from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..schemas import PlanCreate, PlanGenerateIn, TaskCreate
from ..services import plan_service

router = APIRouter(prefix="/api/plans", tags=["学习计划"])


@router.get("")
def list_plans(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return plan_service.list_plans(db, user.id)


@router.post("")
def create_plan(data: PlanCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return plan_service.create_plan(db, user, data)


@router.post("/generate")
async def generate_plan(data: PlanGenerateIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return await plan_service.generate(db, user, data)


@router.post("/{plan_id}/tasks")
def add_task(plan_id: int, data: TaskCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return plan_service.add_task(db, user, plan_id, data)


@router.post("/{plan_id}/tasks/{task_id}/checkin")
def checkin(plan_id: int, task_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return plan_service.checkin(db, user, plan_id, task_id)