import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from langchain_core.messages import HumanMessage, AIMessage


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_llm():
    """Mock LLM 返回固定响应，不发起真实 API 调用。"""
    llm = AsyncMock()
    return llm


@pytest.fixture
def mock_pool():
    """Mock asyncpg 连接池。"""
    pool = AsyncMock()
    conn = AsyncMock()
    pool.acquire.return_value.__aenter__ = AsyncMock(return_value=conn)
    pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    return pool, conn


@pytest.fixture
def mock_embedder():
    embedder = AsyncMock()
    embedder.aembed_query = AsyncMock(return_value=[0.1] * 1024)
    return embedder
