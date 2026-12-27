"""数据库引擎、会话与初始化。"""
import pymysql
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import settings

engine = create_engine(settings.db_url, pool_pre_ping=True, pool_recycle=3600, echo=False)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_database() -> None:
    """库已存在则跳过；不存在才尝试创建（托管型 MySQL 常不授予建库权限，此时给出明确报错）。"""
    conn = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SHOW DATABASES LIKE %s", (settings.DB_NAME,))
            if cur.fetchone():
                return
            try:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{settings.DB_NAME}` DEFAULT CHARACTER SET utf8mb4"
                )
                conn.commit()
            except pymysql.MySQLError as exc:  # noqa: PERF203
                raise RuntimeError(
                    f"数据库 `{settings.DB_NAME}` 不存在且当前账号无权创建：请先在托管平台控制台建库，"
                    f"再导入 sql/schema.sql（原始错误：{exc}）"
                ) from exc
    finally:
        conn.close()


def init_db() -> None:
    ensure_database()
    from . import models  # noqa: F401  确保模型已注册到 Base.metadata

    Base.metadata.create_all(bind=engine)