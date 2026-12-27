"""测评引擎：按薄弱点出题、提交批改、回写学生画像。"""
import json

from sqlalchemy.orm import Session

from ..llm import mock_engine
from ..models import Assessment
from . import profile_service

DIMS = ("concept", "logic", "compute", "express")
MAX_ITEMS = 5
_STORE: dict = {}  # {f"{user_id}:{type}": {"items": [...], "key": {...}}}


def generate(db: Session, user, data) -> dict:
    profile = profile_service.get_or_create(db, user.id)
    weak = profile_service.as_dict(profile)["weak_points"]
    items, key = mock_engine.pick_questions(weak, MAX_ITEMS)
    _STORE[f"{user.id}:{data.type}"] = {"items": items, "key": key}
    return {"items": items}


def submit(db: Session, user, data) -> dict:
    store = _STORE.get(f"{user.id}:{data.type}")
    if not store:
        items, key = mock_engine.pick_questions([], MAX_ITEMS)
        store = {"items": items, "key": key}
    items, key = store["items"], store["key"]

    answers = {}
    for ans in data.answers:
        value = (ans.answer or "").strip()
        answers[int(ans.item_id)] = value[:1].upper() if value else ""

    total = len(items)
    correct = 0
    dim_total, dim_correct = {}, {}
    wrong_topics, right_topics = [], []
    for item in items:
        meta = key.get(item["id"]) or {}
        dim = meta.get("dim") or "concept"
        dim_total[dim] = dim_total.get(dim, 0) + 1
        if answers.get(item["id"], "") == meta.get("answer"):
            correct += 1
            dim_correct[dim] = dim_correct.get(dim, 0) + 1
            right_topics.append(meta.get("topic", ""))
        else:
            wrong_topics.append(meta.get("topic", ""))

    score = int(round(correct * 100 / total)) if total else 0
    detail = {}
    for dim in DIMS:
        if dim_total.get(dim):
            detail[dim] = int(round(dim_correct.get(dim, 0) * 100 / dim_total[dim]))
        else:
            detail[dim] = score
    detail["score"] = score
    detail["correct"] = correct
    detail["total"] = total

    weak_topics = [t for t in dict.fromkeys(wrong_topics) if t]
    summary = f"本次测评共 {total} 题，答对 {correct} 题，得分 {score}。"
    if weak_topics:
        summary += "需要加强的知识点：" + "、".join(weak_topics[:4]) + "。"
    else:
        summary += "各维度表现均衡，建议提高题目难度继续巩固。"

    db.add(
        Assessment(
            user_id=user.id,
            type=data.type or "diagnosis",
            score=score,
            mastery_detail=json.dumps(detail, ensure_ascii=False),
            summary=summary,
        )
    )

    profile = profile_service.get_or_create(db, user.id)
    profile_service.blend_radar(profile, {dim: detail[dim] for dim in DIMS}, 0.4)
    for topic in weak_topics:
        profile_service.add_weak(db, profile, topic, strength=False)
    for topic in dict.fromkeys(right_topics):
        if topic and topic not in weak_topics:
            profile_service.add_weak(db, profile, topic, strength=True)
    db.commit()
    db.refresh(profile)

    return {
        "score": score,
        "mastery_detail": detail,
        "summary": summary,
        "updated_profile": profile_service.as_dict(profile),
    }