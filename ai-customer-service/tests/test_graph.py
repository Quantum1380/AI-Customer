"""LangGraph 节点单元测试。"""
import pytest
from unittest.mock import AsyncMock
from langchain_core.messages import HumanMessage

from app.graph.state import CustomerServiceState
from app.graph.nodes import (
    entity_extractor_node,
    context_router_node,
    response_builder,
)


class TestEntityExtractor:
    @pytest.mark.asyncio
    async def test_extracts_order_id(self):
        state = CustomerServiceState(user_query="ORD-20240601-001 到哪了")
        result = await entity_extractor_node(state)
        assert result["extracted_entities"] == {"order_id": "ORD-20240601-001"}

    @pytest.mark.asyncio
    async def test_no_entities(self):
        state = CustomerServiceState(user_query="退货要多久")
        result = await entity_extractor_node(state)
        assert result["extracted_entities"] == {}


class TestContextRouter:
    @pytest.mark.asyncio
    async def test_faq_fast_path(self):
        """高置信度 FAQ → faq_direct，预填 raw_answer。"""
        state = CustomerServiceState(
            user_query="怎么退货",
            retrieved_docs=[
                {
                    "id": 1,
                    "question": "如何申请退款？",
                    "content": "进入订单页面点击申请退款即可。",
                    "source_type": "faq",
                    "rerank_score": 0.92,
                }
            ],
        )
        result = await context_router_node(state)
        assert result["route_decision"] == "faq_direct"
        assert "申请退款" in result["raw_answer"]

    @pytest.mark.asyncio
    async def test_order_id_triggers_data_fetcher(self):
        state = CustomerServiceState(
            user_query="ORD-20240601-001",
            extracted_entities={"order_id": "ORD-20240601-001"},
            retrieved_docs=[],
        )
        result = await context_router_node(state)
        assert result["route_decision"] == "data_fetcher"

    @pytest.mark.asyncio
    async def test_low_confidence_llm_agent(self):
        state = CustomerServiceState(
            user_query="今天天气怎么样",
            retrieved_docs=[
                {
                    "id": 3,
                    "question": "支持哪些支付方式？",
                    "content": "支持支付宝、微信等。",
                    "source_type": "faq",
                    "rerank_score": 0.62,
                }
            ],
        )
        result = await context_router_node(state)
        assert result["route_decision"] == "llm_agent"

    @pytest.mark.asyncio
    async def test_empty_retrieval_llm_agent(self):
        state = CustomerServiceState(
            user_query="复杂问题",
            retrieved_docs=[],
        )
        result = await context_router_node(state)
        assert result["route_decision"] == "llm_agent"

    @pytest.mark.asyncio
    async def test_product_not_faq_direct(self):
        """商品结果即使分数高也不走 faq_direct。"""
        state = CustomerServiceState(
            user_query="有没有耳机",
            retrieved_docs=[
                {
                    "id": "P-20001",
                    "name": "Apple AirPods Pro 2",
                    "source_type": "product",
                    "rerank_score": 0.90,
                }
            ],
        )
        result = await context_router_node(state)
        assert result["route_decision"] == "llm_agent"


class TestResponseBuilder:
    @pytest.mark.asyncio
    async def test_passes_through_raw_answer(self):
        state = CustomerServiceState(raw_answer="这是客服的回答")
        result = await response_builder(state)
        assert result["final_response"] == "这是客服的回答"

    @pytest.mark.asyncio
    async def test_adds_source_citations(self):
        state = CustomerServiceState(
            raw_answer="您可以通过以下方式退款...",
            route_decision="llm_agent",
            retrieved_docs=[
                {"id": 1, "question": "如何退款？", "category": "退款", "source_type": "faq"},
                {"id": 2, "question": "退款时效", "category": "退款", "source_type": "faq"},
            ],
        )
        result = await response_builder(state)
        assert "参考来源" in result["final_response"]
        assert "如何退款？" in result["final_response"]

    @pytest.mark.asyncio
    async def test_faq_direct_skips_citations(self):
        state = CustomerServiceState(
            raw_answer="标准FAQ答案",
            route_decision="faq_direct",
            retrieved_docs=[
                {"id": 1, "question": "如何退款？", "source_type": "faq"},
            ],
        )
        result = await response_builder(state)
        assert "参考来源" not in result["final_response"]

    @pytest.mark.asyncio
    async def test_error_returns_apology(self):
        state = CustomerServiceState(error="something broke", raw_answer="xxx")
        result = await response_builder(state)
        assert "系统暂时遇到问题" in result["final_response"]

    @pytest.mark.asyncio
    async def test_escalate_appends_notice(self):
        state = CustomerServiceState(raw_answer="需要人工介入", should_escalate=True)
        result = await response_builder(state)
        assert "转接人工客服" in result["final_response"]
