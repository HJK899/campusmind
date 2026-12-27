"""FastAPI 入口：注册路由、CORS、静态前端托管、启动时自动建库建表并播种智能体。"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import SessionLocal, init_db
from .routers import (
    agents as agents_router,
    assessment as assessment_router,
    auth as auth_router,
    chat as chat_router,
    dashboard as dashboard_router,
    interview as interview_router,
    knowledge as knowledge_router,
    plans as plans_router,
    wrongq as wrongq_router,
)

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


def _seed_agents() -> None:
    """agent 表为空时写入 5 个初始智能体（与 sql/seed_agents.sql 等价）。"""
    from .llm.prompts import seed_agent_rows
    from .models import Agent

    db = SessionLocal()
    try:
        if db.query(Agent).count() == 0:
            for row in seed_agent_rows():
                db.add(Agent(**row))
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    _seed_agents()
    yield


app = FastAPI(title="CampusMind · 智学众智 API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _allow_embedding(request, call_next):
    """允许第三方站点（如比赛作品展示页）用 iframe 嵌入本站：显式放行 frame-ancestors，并清掉 X-Frame-Options。"""
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = "frame-ancestors *"
    if "x-frame-options" in response.headers:
        del response.headers["x-frame-options"]
    return response

for router in (
    auth_router.router,
    agents_router.router,
    chat_router.router,
    plans_router.router,
    wrongq_router.router,
    assessment_router.router,
    dashboard_router.router,
    interview_router.router,
    knowledge_router.router,
):
    app.include_router(router)


@app.get("/api/health")
def health():
    live = settings.llm_enabled
    return {"status": "ok", "llm": "live" if live else "mock", "model": settings.LLM_MODEL if live else None}


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")