"""错题本服务：录入、列表、归因分析（LLM 结构化输出 + mock 兜底）。"""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..llm import gateway, mock_engine
from ..llm.prompts import build_prompt
from ..models import WrongQuestion
from ..schemas import WrongQIn
from . import profile_service

ERROR_TYPES = ("概念不清", "计算失误", "思路错误", "审题问题")
ERROR_DIM = {"概念不清": "concept", "计算失误": "compute", "思路错误": "logic", "审题问题": "express"}


def wq_dict(row: WrongQuestion) -> dict:
    return {
        "id": row.id,
        "question": row.question,
        "student_answer": row.student_answer,
        "correct_answer": row.correct_answer,
        "error_type": row.error_type,
        "knowledge_point": row.knowledge_point,
        "mastery": int(row.mastery or 0),
        "source": row.source,
        "created_at": row.created_at,
    }


def list_wrong(db: Session, user_id: int) -> list:
    rows = (
        db.query(WrongQuestion)
        .filter(WrongQuestion.user_id == user_id)
        .order_by(WrongQuestion.id.desc())
        .all()
    )
    return [wq_dict(r) for r in rows]


def create(db: Session, user, data: WrongQIn) -> dict:
    row = WrongQuestion(
        user_id=user.id,
        question=(data.question or "").strip(),
        student_answer=data.student_answer or "",
        correct_answer=data.correct_answer or "",
        source=data.source or "chat",
    )
    if not row.question:
        raise HTTPException(status_code=400, detail="题干不能为空")
    db.add(row)
    db.commit()
    db.refresh(row)
    return wq_dict(row)


def _validate(obj: dict, fallback: dict):
    """校验模型返回的归因 JSON；不合法时用 mock 结果。"""
    if not isinstance(obj, dict):
        return fallback
    error_type = str(obj.get("error_type") or "").strip()
    if error_type not in ERROR_TYPES:
        return fallback
    try:
        mastery = int(round(float(obj.get("mastery", fallback["mastery"]))))
    except (TypeError, ValueError):
        mastery = fallback["mastery"]
    return {
        "error_type": error_type,
        "knowledge_point": str(obj.get("knowledge_point") or fallback["knowledge_point"]).strip()[:120],
        "mastery": max(0, min(100, mastery)),
        "remedy": str(obj.get("remedy") or mock_engine.REMEDY[error_type]).strip()[:300],
    }


async def analyze(db: Session, user, qid: int) -> dict:
    row = db.get(WrongQuestion, qid)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="错题不存在")
    fallback = mock_engine.mock_analyze_payload(row.question, row.student_answer, row.correct_answer)

    payload = None
    if settings.llm_enabled:
        prompt = build_prompt("analyzer", {})
        text = await gateway.chat(
            [
                {
                    "role": "user",
                    "content": f"题目：{row.question}\n学生作答：{row.student_answer}\n正确答案：{row.correct_answer}\n请归因并仅输出 JSON。",
                }
            ],
            prompt,
        )
        payload = _validate(gateway.parse_json(text), fallback)
    result = payload or fallback

    row.error_type = result["error_type"]
    row.knowledge_point = result["knowledge_point"]
    row.mastery = result["mastery"]

    profile = profile_service.get_or_create(db, user.id)
    profile_service.add_weak(db, profile, row.knowledge_point)
    profile_service.shrink_dim(profile, ERROR_DIM[result["error_type"]], -2)
    db.commit()

    return {
        "id": row.id,
        "error_type": row.error_type,
        "knowledge_point": row.knowledge_point,
        "mastery": row.mastery,
        "remedy": result["remedy"],
    }