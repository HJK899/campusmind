"""ORM 模型：与 sql/schema.sql 一一对应。"""
from sqlalchemy import (
    BigInteger,
    Column,
    Date,
    DateTime,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)

from .database import Base


class User(Base):
    __tablename__ = "user"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(64), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    nickname = Column(String(64))
    scene = Column(String(32))
    goal = Column(String(255))
    level = Column(String(16))
    created_at = Column(DateTime, server_default=func.now())


class Agent(Base):
    __tablename__ = "agent"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(64), nullable=False)
    role = Column(String(64), nullable=False, unique=True)
    tags = Column(String(255))
    description = Column(String(500))
    system_prompt = Column(Text)
    params = Column(Text)
    enabled = Column(SmallInteger, default=1)
    sort_no = Column(Integer, default=0)


class Conversation(Base):
    __tablename__ = "conversation"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    agent_id = Column(BigInteger)
    scene = Column(String(32))
    title = Column(String(128))
    created_at = Column(DateTime, server_default=func.now())


class Message(Base):
    __tablename__ = "message"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    conversation_id = Column(BigInteger, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False)
    role = Column(String(16), nullable=False)
    agent_id = Column(BigInteger)
    content = Column(Text)
    tokens = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())


class Plan(Base):
    __tablename__ = "plan"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    title = Column(String(128), nullable=False)
    milestone = Column(String(255))
    start_date = Column(Date)
    end_date = Column(Date)
    status = Column(String(16), default="active")
    created_at = Column(DateTime, server_default=func.now())


class PlanTask(Base):
    __tablename__ = "plan_task"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    plan_id = Column(BigInteger, nullable=False, index=True)
    content = Column(String(255), nullable=False)
    priority = Column(String(16), default="mid")
    estimate_minutes = Column(Integer, default=30)
    due_date = Column(Date)
    done = Column(SmallInteger, default=0)
    created_at = Column(DateTime, server_default=func.now())


class WrongQuestion(Base):
    __tablename__ = "wrong_question"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    question = Column(Text)
    student_answer = Column(Text)
    correct_answer = Column(Text)
    error_type = Column(String(32))
    knowledge_point = Column(String(128))
    mastery = Column(Integer, default=0)
    source = Column(String(64))
    created_at = Column(DateTime, server_default=func.now())


class Assessment(Base):
    __tablename__ = "assessment"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    type = Column(String(32))
    score = Column(Integer)
    mastery_detail = Column(Text)
    summary = Column(Text)
    created_at = Column(DateTime, server_default=func.now())


class Profile(Base):
    __tablename__ = "profile"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, unique=True)
    weak_points = Column(Text)
    strength_points = Column(Text)
    radar = Column(Text)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class KnowledgeDoc(Base):
    """阶段 3：知识库资料（RAG 检索上下文）。"""

    __tablename__ = "knowledge_doc"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    title = Column(String(128), nullable=False)
    content = Column(Text)
    created_at = Column(DateTime, server_default=func.now())