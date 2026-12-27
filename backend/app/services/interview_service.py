"""模拟面试服务：开局抽题 → 连续追问 → 四维评分（准确性/逻辑性/表达/深度）与改进清单。"""
import json
import uuid

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..llm import gateway, mock_engine
from ..llm.prompts import build_prompt
from ..models import Assessment
from ..schemas import InterviewEvalIn, InterviewStartIn
from . import profile_service

MAX_QUESTIONS = 3
SCORE_KEYS = ("accuracy", "logic", "express", "depth")
DIM_MAP = {"accuracy": "concept", "logic": "logic", "express": "express", "depth": "compute"}
_SESSIONS: dict = {}


def directions() -> list:
    return list(mock_engine.DIRECTIONS)


def _history_text(history: list) -> str:
    return "\n".join(f"问：{h['question']}\n答：{h['answer']}" for h in history)


def _validate_scores(obj: dict):
    if not isinstance(obj, dict):
        return None
    scores = obj.get("scores")
    if not isinstance(scores, dict):
        return None
    clean = {}
    for key in SCORE_KEYS:
        try:
            value = int(round(float(scores.get(key, 60))))
        except (TypeError, ValueError):
            value = 60
        clean[key] = max(0, min(100, value))
    comment = str(obj.get("comment") or "").strip() or "整体表现稳定，继续保持。"
    raw_impr = obj.get("improvements")
    improvements = [str(x).strip() for x in raw_impr if str(x).strip()][:5] if isinstance(raw_impr, list) else []
    return {"scores": clean, "comment": comment[:500], "improvements": improvements}


async def start(db: Session, user, data: InterviewStartIn) -> dict:
    direction = (data.direction or "后端开发").strip()[:40]
    question = mock_engine.mock_interview_question(direction, 0)
    if settings.llm_enabled:
        prompt = build_prompt("interviewer", {"scene": direction})
        text = await gateway.chat(
            [{"role": "user", "content": f"请开始「{direction}」方向的模拟面试，只输出第一个问题。"}],
            prompt,
        )
        if text and text.strip():
            question = text.strip()[:500]
    session_id = uuid.uuid4().hex
    _SESSIONS[session_id] = {"user_id": user.id, "direction": direction, "history": [], "current": question}
    return {"session_id": session_id, "question": question}


async def evaluate(db: Session, user, data: InterviewEvalIn) -> dict:
    session = _SESSIONS.get(data.session_id)
    if not session or session["user_id"] != user.id:
        raise HTTPException(status_code=404, detail="面试会话不存在或已结束")
    answer = (data.answer or "").strip()
    if not answer:
        raise HTTPException(status_code=400, detail="回答不能为空")

    session["history"].append({"question": session["current"], "answer": answer})

    if len(session["history"]) < MAX_QUESTIONS:
        idx = len(session["history"])
        follow = None
        if settings.llm_enabled:
            prompt = build_prompt("interviewer", {"scene": session["direction"]})
            follow = await gateway.chat(
                [{"role": "user", "content": _history_text(session["history"]) + "\n请根据上面回答继续追问下一个问题，只输出问题。"}],
                prompt,
            )
        if not follow or not follow.strip():
            follow = mock_engine.mock_interview_question(session["direction"], idx)
        session["current"] = follow.strip()[:500]
        return {"follow_up": session["current"]}

    result = None
    if settings.llm_enabled:
        prompt = build_prompt("interviewer", {"scene": session["direction"]})
        text = await gateway.chat(
            [{"role": "user", "content": _history_text(session["history"]) + "\n面试结束，请按 JSON 输出四维评分、点评与改进清单。"}],
            prompt,
        )
        result = _validate_scores(gateway.parse_json(text))
    if result is None:
        result = mock_engine.mock_interview_scores(session["direction"], session["history"])

    scores = result["scores"]
    avg = int(round(sum(scores[k] for k in SCORE_KEYS) / 4))
    db.add(
        Assessment(
            user_id=user.id,
            type="mock_interview",
            score=avg,
            mastery_detail=json.dumps(scores, ensure_ascii=False),
            summary=result["comment"],
        )
    )
    profile = profile_service.get_or_create(db, user.id)
    profile_service.blend_radar(profile, {DIM_MAP[k]: scores[k] for k in SCORE_KEYS}, 0.35)
    db.commit()

    _SESSIONS.pop(data.session_id, None)
    return {"scores": scores, "comment": result["comment"], "improvements": result["improvements"]}