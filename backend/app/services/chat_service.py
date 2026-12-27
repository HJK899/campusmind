"""对话服务：定位智能体 → 落库消息 → LLM/ mock 生成 → 落库回复，返回契约字段。"""
import json
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..llm import gateway, mock_engine
from ..llm.prompts import TEMPLATES, build_prompt, fill_template
from ..models import Conversation, Message
from ..schemas import ChatIn
from ..agents import registry
from ..agents import router as agent_router
from . import knowledge_service, profile_service


def _agent_temperature(agent) -> float:
    try:
        params = json.loads(agent.params or "{}")
        return float(params.get("temperature", 0.7))
    except Exception:  # noqa: BLE001
        return 0.7


def _context(db: Session, user) -> dict:
    profile = profile_service.get_or_create(db, user.id)
    data = profile_service.as_dict(profile)
    return {
        "scene": user.scene,
        "level": user.level,
        "goal": user.goal or "",
        "weak_points": data["weak_points"],
    }


def _resolve_agent(db: Session, user, payload: ChatIn):
    agent = None
    if payload.agent_id:
        agent = registry.get_agent(db, payload.agent_id)
    if agent is None and payload.auto_route:
        role = agent_router.route_intent(payload.message)
        agent = registry.get_agent_by_role(db, role)
    if agent is None and payload.conversation_id:
        conv = db.get(Conversation, payload.conversation_id)
        if conv and conv.user_id == user.id and conv.agent_id:
            agent = registry.get_agent(db, conv.agent_id)
    if agent is None:
        agent = registry.get_agent_by_role(db, "tutor")
    if agent is None:
        raise HTTPException(status_code=500, detail="智能体未初始化，请先执行 seed_agents.sql")
    return agent


async def chat(db: Session, user, payload: ChatIn) -> dict:
    message = (payload.message or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    agent = _resolve_agent(db, user, payload)

    conv = None
    if payload.conversation_id:
        conv = db.query(Conversation).filter(
            Conversation.id == payload.conversation_id, Conversation.user_id == user.id
        ).first()
    if conv is None:
        conv = Conversation(user_id=user.id, agent_id=agent.id, scene=user.scene, title=message[:40])
        db.add(conv)
        db.flush()
    elif conv.agent_id != agent.id:
        conv.agent_id = agent.id

    db.add(Message(conversation_id=conv.id, user_id=user.id, role="user", content=message))
    db.flush()

    rows = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.id.desc())
        .limit(10)
        .all()
    )
    history = [{"role": m.role, "content": m.content or ""} for m in reversed(rows) if m.role in ("user", "assistant")]

    ctx = _context(db, user)
    template = agent.system_prompt or TEMPLATES.get(agent.role, TEMPLATES["tutor"])
    system_prompt = fill_template(template, ctx)

    refs = knowledge_service.retrieve(db, user.id, message)
    if refs:
        joined = "\n".join(f"- 《{r['title']}》：{r['snippet']}" for r in refs)
        system_prompt += f"\n\n【参考资料（来自学生上传的知识库，回答时请优先参考并注明出处）】\n{joined}"

    reply: Optional[str] = await gateway.chat(history, system_prompt, temperature=_agent_temperature(agent))
    if not reply:
        reply = mock_engine.mock_reply(agent.role, message, ctx)
        if refs and agent.role == "tutor":
            reply += f"\n\n（已参考你的知识库：《{refs[0]['title']}》）"

    db.add(
        Message(
            conversation_id=conv.id,
            user_id=user.id,
            role="assistant",
            agent_id=agent.id,
            content=reply,
            tokens=max(1, len(reply) // 2),
        )
    )
    db.commit()

    return {
        "conversation_id": conv.id,
        "agent": {"id": agent.id, "name": agent.name, "role": agent.role},
        "reply": reply,
        "actions": ["add_wrong", "similar_question", "add_plan"],
    }


def list_conversations(db: Session, user_id: int) -> list:
    rows = (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.id.desc())
        .limit(20)
        .all()
    )
    return [
        {"id": c.id, "title": c.title, "agent_id": c.agent_id, "created_at": c.created_at}
        for c in rows
    ]


def history(db: Session, user, conversation_id: int) -> list:
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id, Conversation.user_id == user.id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="会话不存在")
    rows = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.id.asc())
        .limit(200)
        .all()
    )
    return [
        {"id": m.id, "role": m.role, "agent_id": m.agent_id, "content": m.content, "created_at": m.created_at}
        for m in rows
    ]