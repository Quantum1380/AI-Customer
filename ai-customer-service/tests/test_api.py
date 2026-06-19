"""
FastAPI 端点集成测试。
使用 httpx.AsyncClient + TestClient，mock 掉 AppState。
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from httpx import AsyncClient, ASGITransport

from app.main import create_app
from app.graph.state import CustomerServiceState


def make_mock_state(**kwargs) -> CustomerServiceState:
    defaults = {
        "session_id": "test-session-001",
        "route_decision": "llm_agent",
        "final_response": "您的订单已发货，预计明天送达。",
        "error": "",
        "should_escalate": False,
        "raw_answer": "您的订单已发货，预计明天送达。",
        "retrieved_docs": [
            {"id": 1, "question": "物流查询", "source_type": "faq"},
        ],
    }
    defaults.update(kwargs)
    return CustomerServiceState(**defaults)


@pytest.fixture
def mock_app_state():
    state = MagicMock()
    state.pool.acquire.return_value.__aenter__ = AsyncMock(
        return_value=MagicMock(fetchval=AsyncMock(return_value=1))
    )
    state.pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    state.graph.ainvoke = AsyncMock(return_value=make_mock_state())
    return state


@pytest.fixture
def app(mock_app_state):
    application = create_app()
    application.state.app_state = mock_app_state
    return application


@pytest.mark.asyncio
async def test_chat_endpoint_success(app, mock_app_state):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post("/v1/chat", json={
            "message": "我的订单ORD-20240601-001到哪了？",
            "session_id": "test-session-001",
        })

    assert resp.status_code == 200
    data = resp.json()
    assert data["route"] == "llm_agent"
    assert "faq" in data["retrieval_sources"]
    assert len(data["answer"]) > 0
    assert "latency_ms" in data


@pytest.mark.asyncio
async def test_chat_missing_message(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post("/v1/chat", json={})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_health_endpoint(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("ok", "degraded")
