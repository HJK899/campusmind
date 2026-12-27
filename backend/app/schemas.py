"""Pydantic 请求/响应模型，字段名与接口契约一致。"""
from datetime import date
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


# ---------- 认证 ----------
class RegisterIn(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=6, max_length=64)
    nickname: Optional[str] = None
    scene: str = "course"
    goal: str = ""
    level: str = "beginner"


class LoginIn(BaseModel):
    username: str
    password: str


# ---------- 智能体 ----------
class AgentOut(BaseModel):
    id: int
    name: str
    role: str
    tags: Optional[str] = ""
    description: Optional[str] = ""
    enabled: int = 1


class AgentUpsert(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    tags: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    params: Optional[str] = None
    enabled: Optional[int] = None
    sort_no: Optional[int] = None


# ---------- 对话 ----------
class ChatIn(BaseModel):
    conversation_id: Optional[int] = None
    agent_id: Optional[int] = None
    message: str = Field(min_length=1)
    auto_route: bool = False


# ---------- 计划 ----------
class PlanCreate(BaseModel):
    title: str
    milestone: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class TaskCreate(BaseModel):
    content: str
    priority: str = "mid"
    estimate_minutes: int = 30
    due_date: Optional[date] = None


class PlanGenerateIn(BaseModel):
    goal: str = ""
    weak_points: Optional[List[str]] = None


# ---------- 错题 ----------
class WrongQIn(BaseModel):
    question: str
    student_answer: str = ""
    correct_answer: str = ""
    source: str = "chat"


# ---------- 测评 ----------
class AssessmentGenerateIn(BaseModel):
    type: str = "diagnosis"


class AnswerItem(BaseModel):
    item_id: int
    answer: str


class AssessmentSubmitIn(BaseModel):
    type: str = "diagnosis"
    answers: List[AnswerItem] = Field(default_factory=list)


# ---------- 模拟面试 ----------
class InterviewStartIn(BaseModel):
    direction: str = "后端开发"


class InterviewEvalIn(BaseModel):
    session_id: str
    answer: str


# ---------- 知识库 ----------
class KnowledgeIn(BaseModel):
    title: str
    content: str


class MasteryDetail(BaseModel):
    """结构化输出的通用兜底结构（供 LLM JSON 校验使用）。"""

    scores: Dict[str, int] = Field(default_factory=dict)
    comment: str = ""
    improvements: List[str] = Field(default_factory=list)