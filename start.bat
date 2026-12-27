@echo off
chcp 65001 >nul
cd /d %~dp0
if not exist backend\.env copy backend\.env.example backend\.env
if not exist backend\.env echo 请先按 README 配置 backend\.env
echo [CampusMind] 安装依赖（首次可能需要 1-2 分钟）...
python -m pip install -q -r backend\requirements.txt
echo [CampusMind] 启动后端：http://localhost:8000
start "" http://localhost:8000/
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause