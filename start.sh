#!/usr/bin/env bash
# CampusMind 一键启动：装依赖 → 启动 FastAPI（同时托管前端）
set -e
cd "$(dirname "$0")"
[ -f backend/.env ] || cp backend/.env.example backend/.env
python -m pip install -q -r backend/requirements.txt
cd backend
echo "[CampusMind] 服务地址：http://localhost:8000  （Ctrl+C 停止）"
exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000