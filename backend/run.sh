#!/usr/bin/env bash
# 一键启动后端（Linux / macOS / Git Bash）
set -e
cd "$(dirname "$0")"
if [ ! -f .env ]; then
  cp .env.example .env
  echo "[CampusMind] 已生成 .env，请按需填写 DB_PASSWORD / LLM_API_KEY 后重新启动"
fi
python -m pip install -q -r requirements.txt
exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000