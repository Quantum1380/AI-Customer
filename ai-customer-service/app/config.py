from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from dotenv import load_dotenv

# 用 config.py 所在目录的父目录定位 .env，避免调试时工作目录不对导致读不到
_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_ENV_FILE, override=True)

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # OpenAI
    openai_api_key: str = Field(..., description="OpenAI API Key")
    openai_model: str = "gpt-4o"
    openai_embedding_model: str = "text-embedding-v3"  # 已弃用，保留兼容
    openai_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    # 本地 Embedding 模型
    local_embedding_model: str = "BAAI/bge-small-zh-v1.5"
    local_embedding_dir: str = "model"

    # PostgreSQL
    postgres_dsn: str = "postgresql://rag:rag123@postgres:5432/customer_service"
    db_pool_min_size: int = 5
    db_pool_max_size: int = 20

    # LangSmith（留空则不启用 tracing）
    langchain_api_key: str = ""
    langchain_tracing_v2: str = "false"
    langchain_project: str = "ai-customer-service"

    # Auth / JWT
    jwt_secret: str = "change-me-in-production-use-a-strong-random-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24小时

    # App
    app_env: str = "production"
    cors_origins: list[str] = ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
