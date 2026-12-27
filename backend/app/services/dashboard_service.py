"""数据看板服务：能力雷达、近 7 天练习量与错题趋势、计划完成率（全部来自数据库聚合）。"""
from datetime import date, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import Assessment, Message, Plan, PlanTask, WrongQuestion
from . import profile_service


def _count_by_day(rows) -> dict:
    out = {}
    for day, count in rows:
        out[str(day)] = int(count)
    return out


def summary(db: Session, user) -> dict:
    profile = profile_service.get_or_create(db, user.id)
    data = profile_service.as_dict(profile)

    today = date.today()
    start = today - timedelta(days=6)

    msg_rows = (
        db.query(func.date(Message.created_at), func.count(Message.id))
        .filter(Message.user_id == user.id, Message.role == "user", Message.created_at >= start)
        .group_by(func.date(Message.created_at))
        .all()
    )
    ass_rows = (
        db.query(func.date(Assessment.created_at), func.count(Assessment.id))
        .filter(Assessment.user_id == user.id, Assessment.created_at >= start)
        .group_by(func.date(Assessment.created_at))
        .all()
    )
    wq_rows = (
        db.query(func.date(WrongQuestion.created_at), func.count(WrongQuestion.id))
        .filter(WrongQuestion.user_id == user.id, WrongQuestion.created_at >= start)
        .group_by(func.date(WrongQuestion.created_at))
        .all()
    )
    msgs, asses, wrongs = _count_by_day(msg_rows), _count_by_day(ass_rows), _count_by_day(wq_rows)

    trend = []
    for offset in range(6, -1, -1):
        day = (today - timedelta(days=offset)).isoformat()
        trend.append(
            {
                "date": day,
                "practice": msgs.get(day, 0) + asses.get(day, 0),
                "wrong": wrongs.get(day, 0),
            }
        )

    done_rows = (
        db.query(PlanTask.done)
        .join(Plan, Plan.id == PlanTask.plan_id)
        .filter(Plan.user_id == user.id)
        .all()
    )
    total = len(done_rows)
    done = sum(1 for (v,) in done_rows if v)
    completion_rate = round(done * 100 / total, 1) if total else 0

    return {
        "radar": data["radar"],
        "trend": trend,
        "completion_rate": completion_rate,
        "weak_points": data["weak_points"],
        "strength_points": data["strength_points"],
    }