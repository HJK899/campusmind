@echo off
chcp 65001 >nul
cd /d %~dp0
if not exist .env copy .env.example .env
python -m pip install -q -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause