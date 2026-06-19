import os
import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.config import get_settings
from app.db.pool import create_pool
from app.dependencies import AppState
from app.routes.chat import router as chat_router
from app.routes.health import router as health_router
from app.routes.auth import router as auth_router
from app.routes.user import router as user_router
from app.routes.product import router as product_router
from app.routes.order import router as order_router
from app.monitoring.metrics import setup_metrics
import uvicorn

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_log_level,
        structlog.processors.JSONRenderer(),
    ]
)

logger = structlog.get_logger()
settings = get_settings()

# 配置 LangSmith tracing（留空则不启用）
if settings.langchain_api_key:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langchain_project


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("starting_up", env=settings.app_env)
    pool = await create_pool(settings.postgres_dsn, settings)
    app.state.app_state = await AppState.create(pool, settings)
    logger.info("startup_complete")
    yield
    await pool.close()
    logger.info("shutdown_complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Customer Service",
        description="企业级智能客服 RAG 系统 - 混合检索 + LangGraph",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.app_env != "production" else None,
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "OPTIONS"],
        allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    setup_metrics(app)

    app.include_router(chat_router, prefix="/v1")
    app.include_router(auth_router, prefix="/v1")
    app.include_router(user_router, prefix="/v1")
    app.include_router(product_router, prefix="/v1")
    app.include_router(order_router, prefix="/v1")
    app.include_router(health_router)

    return app


app = create_app()

if __name__ == "__main__":
    # 启动应用，监听 8000 端口，0.0.0.0 表示监听所有网络接口
    uvicorn.run(app, host="0.0.0.0", port=8000)
