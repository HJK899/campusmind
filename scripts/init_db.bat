@echo off
chcp 65001 >nul
cd /d %~dp0..
if "%DB_PASSWORD%"=="" (
  mysql -uroot --default-character-set=utf8mb4 < sql\schema.sql
  if errorlevel 1 goto err
  mysql -uroot --default-character-set=utf8mb4 < sql\seed_agents.sql
  if errorlevel 1 goto err
  mysql -uroot --default-character-set=utf8mb4 < sql\seed_demo.sql
  if errorlevel 1 goto err
) else (
  mysql -uroot -p%DB_PASSWORD% --default-character-set=utf8mb4 < sql\schema.sql
  if errorlevel 1 goto err
  mysql -uroot -p%DB_PASSWORD% --default-character-set=utf8mb4 < sql\seed_agents.sql
  if errorlevel 1 goto err
  mysql -uroot -p%DB_PASSWORD% --default-character-set=utf8mb4 < sql\seed_demo.sql
  if errorlevel 1 goto err
)
echo [CampusMind] 数据库初始化完成：演示账号 demo / 123456
pause
exit /b 0
:err
echo [CampusMind] 初始化失败：请确认 mysql 命令在 PATH 中、MySQL 已启动、账号口令正确
pause
exit /b 1