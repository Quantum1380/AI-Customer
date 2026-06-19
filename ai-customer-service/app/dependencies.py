"""
AppState 持有所有共享资源（DB连接池、LLM、检索器、LangGraph）。
在 lifespan 中初始化，通过 FastAPI 依赖注入注入到路由处理器。
"""
from __future__ import annotations
import asyncpg
from langchain_openai import ChatOpenAI
from fastapi import Request

from app.config import Settings
from app.retrieval.hybrid_retriever import HybridRetriever
from app.retrieval.reranker import Reranker
from app.embeddings.local_embedder import LocalEmbedder
from app.graph.graph import build_graph


class AppState:
    def __init__(
        self,
        pool: asyncpg.Pool,
        llm: ChatOpenAI,
        retriever: HybridRetriever,
        graph,
    ):
        self.pool = pool
        self.llm = llm
        self.retriever = retriever
        self.graph = graph

    @classmethod
    async def create(cls, pool: asyncpg.Pool, settings: Settings) -> "AppState":
        llm = ChatOpenAI(
            base_url=settings.openai_base_url,
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0.1,
            max_tokens=2048,
        )
        embedder = LocalEmbedder()
        embedder._ensure_model()  # 启动时加载模型，避免首个请求等待 7s+
        reranker = Reranker()
        retriever = HybridRetriever(pool=pool, embedder=embedder, reranker=reranker)
        graph = build_graph(llm=llm, retriever=retriever, pool=pool)
        return cls(pool=pool, llm=llm, retriever=retriever, graph=graph)


def get_app_state(request: Request) -> AppState:
    return request.app.state.app_state


async def get_pool(request: Request):
    """返回数据库连接池（供非 chat 路由使用）。"""
    return request.app.state.app_state.pool


async def get_current_user(request: Request) -> dict:
    """
    从 Authorization 头中提取 JWT 令牌并解码。
    返回当前用户信息 dict: {id, name, email, phone}。
    未认证时抛出 401。
    """
    from fastapi import HTTPException
    from fastapi import status as http_status
    from app.utils.security import decode_access_token

    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=http_status.HTTP_401_UNAUTHORIZED,
            detail="缺少认证令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = auth_header[len("Bearer "):]
    payload = decode_access_token(token)

    pool = request.app.state.app_state.pool
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, name, email, phone FROM users WHERE id = $1",
            payload["sub"],
        )
    if not row:
        raise HTTPException(
            status_code=http_status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在",
        )
    return {"id": row["id"], "name": row["name"], "email": row["email"], "phone": row["phone"]}
