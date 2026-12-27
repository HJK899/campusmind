"""环境变量与运行配置。"""
import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _int(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, str(default)))
    except (TypeError, ValueError):
        return default


class Settings:
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = _int("DB_PORT", 3306)
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "campusmind")
    # 托管型 MySQL（TiDB Cloud Serverless / Aiven MySQL 等）常强制 TLS：
    # DB_SSL=1 打开加密连接；DB_SSL_CA 可选传 CA 文件路径；DB_SSL_VERIFY_CERT=0 可关闭证书校验
    DB_SSL = os.getenv("DB_SSL", "").strip()
    DB_SSL_CA = os.getenv("DB_SSL_CA", "").strip()
    DB_SSL_VERIFY_CERT = os.getenv("DB_SSL_VERIFY_CERT", "1").strip().lower() not in (
        "0", "false", "no", "off",
    )

    LLM_API_BASE = os.getenv("LLM_API_BASE", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    # 优先读 LLM_API_KEY；为空时回退读百炼惯例的 DASHSCOPE_API_KEY（环境变量或 .env 均可）
    LLM_API_KEY = (os.getenv("LLM_API_KEY") or os.getenv("DASHSCOPE_API_KEY") or "").strip()
    LLM_MODEL = os.getenv("LLM_MODEL", "qwen-plus")
    LLM_TIMEOUT = _int("LLM_TIMEOUT", 30)
    LLM_MAX_TOKENS = _int("LLM_MAX_TOKENS", 1024)

    JWT_SECRET = os.getenv("JWT_SECRET", "change_me_in_prod")
    JWT_EXPIRE_HOURS = _int("JWT_EXPIRE_HOURS", 24)

    @property
    def db_url(self) -> str:
        return (
            f"mysql+pymysql://{self.DB_USER}:{quote_plus(self.DB_PASSWORD)}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )

    @property
    def llm_enabled(self) -> bool:
        key = (self.LLM_API_KEY or "").strip()
        return bool(key) and key != "your_bailian_key"


settings = Settings()