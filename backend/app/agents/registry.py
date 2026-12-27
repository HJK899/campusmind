"""智能体注册表：从 agent 表读取配置。"""
from typing import List, Optional

from sqlalchemy.orm import Session

from ..models import Agent


def list_agents(db: Session, only_enabled: bool = True) -> List[Agent]:
    query = db.query(Agent)
    if only_enabled:
        query = query.filter(Agent.enabled == 1)
    return query.order_by(Agent.sort_no.asc(), Agent.id.asc()).all()


def get_agent(db: Session, agent_id: int) -> Optional[Agent]:
    return db.get(Agent, agent_id)


def get_agent_by_role(db: Session, role: str) -> Optional[Agent]:
    return db.query(Agent).filter(Agent.role == role).order_by(Agent.sort_no.asc()).first()