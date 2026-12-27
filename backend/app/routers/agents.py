from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..agents import registry
from ..database import get_db
from ..deps import get_current_user
from ..models import Agent
from ..schemas import AgentUpsert

router = APIRouter(prefix="/api/agents", tags=["智能体"])


def _public(agent: Agent) -> dict:
    return {
        "id": agent.id,
        "name": agent.name,
        "role": agent.role,
        "tags": agent.tags or "",
        "description": agent.description or "",
        "enabled": int(agent.enabled or 0),
    }


def _detail(agent: Agent) -> dict:
    data = _public(agent)
    data.update(
        {
            "system_prompt": agent.system_prompt or "",
            "params": agent.params or "",
            "sort_no": int(agent.sort_no or 0),
            "temperature": _temperature(agent),
        }
    )
    return data


def _temperature(agent: Agent) -> float:
    import json

    try:
        return float(json.loads(agent.params or "{}").get("temperature", 0.7))
    except Exception:  # noqa: BLE001
        return 0.7


@router.get("")
def list_agents(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return [_public(a) for a in registry.list_agents(db, only_enabled=True)]


@router.get("/all")
def list_all_agents(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return [_detail(a) for a in registry.list_agents(db, only_enabled=False)]


@router.post("")
def create_agent(data: AgentUpsert, db: Session = Depends(get_db), user=Depends(get_current_user)):
    name, role = (data.name or "").strip(), (data.role or "").strip()
    if not name or not role:
        raise HTTPException(status_code=400, detail="智能体名称和角色标识（role）不能为空")
    if db.query(Agent).filter(Agent.role == role).first():
        raise HTTPException(status_code=400, detail="角色标识 role 已存在，请换一个")
    agent = Agent(
        name=name[:64],
        role=role[:64],
        tags=(data.tags or "")[:255],
        description=(data.description or "")[:500],
        system_prompt=data.system_prompt or "",
        params=data.params or '{"temperature": 0.7}',
        enabled=int(data.enabled) if data.enabled is not None else 1,
        sort_no=int(data.sort_no) if data.sort_no is not None else 99,
    )
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return _detail(agent)


@router.get("/{agent_id}")
def get_agent(agent_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    agent = registry.get_agent(db, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="智能体不存在")
    return _detail(agent)


@router.put("/{agent_id}")
def update_agent(agent_id: int, data: AgentUpsert, db: Session = Depends(get_db), user=Depends(get_current_user)):
    agent = registry.get_agent(db, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="智能体不存在")
    for field in ("name", "tags", "description", "system_prompt", "params"):
        value = getattr(data, field)
        if value is not None:
            setattr(agent, field, value)
    if data.role is not None and data.role.strip() and data.role.strip() != agent.role:
        if db.query(Agent).filter(Agent.role == data.role.strip()).first():
            raise HTTPException(status_code=400, detail="角色标识 role 已存在")
        agent.role = data.role.strip()[:64]
    if data.enabled is not None:
        agent.enabled = 1 if int(data.enabled) else 0
    if data.sort_no is not None:
        agent.sort_no = int(data.sort_no)
    db.commit()
    db.refresh(agent)
    return _detail(agent)