"""学习计划服务：计划/任务 CRUD、打卡、规划官一键生成。"""
from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..llm import gateway, mock_engine
from ..llm.prompts import build_prompt
from ..models import Plan, PlanTask
from ..schemas import PlanCreate, PlanGenerateIn, TaskCreate
from . import profile_service

PRIORITIES = ("high", "mid", "low")


def task_dict(task: PlanTask) -> dict:
    return {
        "id": task.id,
        "content": task.content,
        "priority": task.priority,
        "estimate_minutes": task.estimate_minutes,
        "due_date": task.due_date,
        "done": int(task.done or 0),
    }


def plan_dict(plan: Plan, tasks: list) -> dict:
    return {
        "id": plan.id,
        "title": plan.title,
        "milestone": plan.milestone,
        "start_date": plan.start_date,
        "end_date": plan.end_date,
        "status": plan.status,
        "tasks": [task_dict(t) for t in tasks],
    }


def list_plans(db: Session, user_id: int) -> list:
    plans = db.query(Plan).filter(Plan.user_id == user_id).order_by(Plan.id.desc()).all()
    result = []
    for plan in plans:
        tasks = (
            db.query(PlanTask)
            .filter(PlanTask.plan_id == plan.id)
            .order_by(PlanTask.done.asc(), PlanTask.due_date.asc(), PlanTask.id.asc())
            .all()
        )
        result.append(plan_dict(plan, tasks))
    return result


def _own_plan(db: Session, user, plan_id: int) -> Plan:
    plan = db.get(Plan, plan_id)
    if not plan or plan.user_id != user.id:
        raise HTTPException(status_code=404, detail="计划不存在")
    return plan


def create_plan(db: Session, user, data: PlanCreate) -> dict:
    plan = Plan(
        user_id=user.id,
        title=(data.title or "学习计划").strip()[:120],
        milestone=data.milestone,
        start_date=data.start_date or date.today(),
        end_date=data.end_date,
        status="active",
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan_dict(plan, [])


def add_task(db: Session, user, plan_id: int, data: TaskCreate) -> dict:
    plan = _own_plan(db, user, plan_id)
    priority = data.priority if data.priority in PRIORITIES else "mid"
    task = PlanTask(
        plan_id=plan.id,
        content=(data.content or "").strip()[:250],
        priority=priority,
        estimate_minutes=int(data.estimate_minutes or 30),
        due_date=data.due_date,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task_dict(task)


def checkin(db: Session, user, plan_id: int, task_id: int) -> dict:
    plan = _own_plan(db, user, plan_id)
    task = db.get(PlanTask, task_id)
    if not task or task.plan_id != plan.id:
        raise HTTPException(status_code=404, detail="任务不存在")
    task.done = 0 if task.done else 1
    db.commit()
    return {"id": task.id, "done": int(task.done or 0)}


def _validate_plan_payload(obj: dict):
    """校验 LLM 返回的计划 JSON，不合法返回 None（调用方走 mock）。"""
    if not isinstance(obj, dict):
        return None
    tasks = obj.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        return None
    cleaned = []
    for item in tasks[:12]:
        if not isinstance(item, dict):
            continue
        content = str(item.get("content") or "").strip()[:250]
        if not content:
            continue
        priority = item.get("priority") if item.get("priority") in PRIORITIES else "mid"
        try:
            minutes = int(item.get("estimate_minutes") or 30)
        except (TypeError, ValueError):
            minutes = 30
        due = item.get("due_date")
        try:
            due_date = date.fromisoformat(str(due)) if due else None
        except ValueError:
            due_date = None
        cleaned.append({"content": content, "priority": priority, "estimate_minutes": max(5, min(480, minutes)), "due_date": due_date})
    if not cleaned:
        return None
    try:
        start_date = date.fromisoformat(str(obj.get("start_date"))) if obj.get("start_date") else date.today()
    except ValueError:
        start_date = date.today()
    try:
        end_date = date.fromisoformat(str(obj.get("end_date"))) if obj.get("end_date") else None
    except ValueError:
        end_date = None
    return {
        "milestone": str(obj.get("milestone") or "AI 学习计划")[:200],
        "start_date": start_date,
        "end_date": end_date,
        "tasks": cleaned,
    }


async def generate(db: Session, user, data: PlanGenerateIn) -> dict:
    profile = profile_service.get_or_create(db, user.id)
    weak = [w for w in (data.weak_points or profile_service.as_dict(profile)["weak_points"] or []) if w]
    goal = (data.goal or user.goal or "夯实专业基础").strip()

    payload = None
    if settings.llm_enabled:
        prompt = build_prompt("planner", {"scene": user.scene, "level": user.level, "goal": goal, "weak_points": weak})
        text = await gateway.chat(
            [{"role": "user", "content": f"我的目标是：{goal}；薄弱点：{'、'.join(weak) or '暂无'}。请生成未来 7 天的学习计划，仅输出 JSON。"}],
            prompt,
        )
        payload = _validate_plan_payload(gateway.parse_json(text))
    if payload is None:
        raw = mock_engine.mock_plan_payload(goal, weak)
        payload = _validate_plan_payload(
            {**raw, "tasks": [{**t, "due_date": date.today() if False else t["due_date"]} for t in raw["tasks"]]}
        )
        for t in payload["tasks"]:
            if isinstance(t["due_date"], str):
                t["due_date"] = date.fromisoformat(t["due_date"])

    plan = Plan(
        user_id=user.id,
        title=f"规划官 · {goal[:40]}",
        milestone=payload["milestone"],
        start_date=payload["start_date"],
        end_date=payload["end_date"],
        status="active",
    )
    db.add(plan)
    db.flush()
    created = []
    for item in payload["tasks"]:
        task = PlanTask(
            plan_id=plan.id,
            content=item["content"],
            priority=item["priority"],
            estimate_minutes=item["estimate_minutes"],
            due_date=item["due_date"],
        )
        db.add(task)
        created.append(task)
    if not (user.goal or "").strip():
        user.goal = goal
    db.commit()
    for task in created:
        db.refresh(task)
    return {"plan_id": plan.id, "tasks": [task_dict(t) for t in created]}