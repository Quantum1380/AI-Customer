import asyncpg
from app.config import Settings


async def create_pool(dsn: str, settings: Settings) -> asyncpg.Pool:
    # asyncpg 使用 postgresql:// 协议前缀
    pool = await asyncpg.create_pool(
        dsn=dsn.replace("postgresql+asyncpg://", "postgresql://"),
        min_size=settings.db_pool_min_size,
        max_size=settings.db_pool_max_size,
        command_timeout=10,
        server_settings={"application_name": "ai-customer-service"},
    )
    return pool
