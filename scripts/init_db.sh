#!/usr/bin/env bash
# 手动初始化数据库：建表 + 5 个初始智能体 + demo 演示数据（幂等）
# 用法：bash scripts/init_db.sh   （可用环境变量 DB_USER / DB_PASSWORD 覆盖，默认 root 无口令）
set -e
cd "$(dirname "$0")/.."

DB_USER="${DB_USER:-root}"
DB_PASSWORD="${DB_PASSWORD:-}"
if [ -z "$DB_PASSWORD" ]; then
  MYSQL=(mysql -u"$DB_USER" --default-character-set=utf8mb4)
else
  MYSQL=(mysql -u"$DB_USER" "-p$DB_PASSWORD" --default-character-set=utf8mb4)
fi

"${MYSQL[@]}" < sql/schema.sql
"${MYSQL[@]}" < sql/seed_agents.sql
"${MYSQL[@]}" < sql/seed_demo.sql
echo "[CampusMind] 数据库初始化完成：演示账号 demo / 123456"