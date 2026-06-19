"""
LangGraph 工作流组装。

工作流：
  entity_extractor → hybrid_retriever → context_router
    ├─ faq_direct → response_builder
    ├─ data_fetcher → unified_agent → response_builder
    └─ llm_agent → response_builder
"""
from functools import partial

import asyncpg
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

from app.graph.state import CustomerServiceState
from app.graph.nodes import (
    entity_extractor_node,
    hybrid_retriever_node,
    context_router_node,
    data_fetcher_node,
    unified_agent,
    response_builder,
)
from app.retrieval.hybrid_retriever import HybridRetriever


def build_graph(
    llm: ChatOpenAI,
    retriever: HybridRetriever,
    pool: asyncpg.Pool,
):
    builder = StateGraph(CustomerServiceState)

    builder.add_node("entity_extractor", entity_extractor_node)
    builder.add_node("hybrid_retriever", partial(hybrid_retriever_node, retriever=retriever))
    builder.add_node("context_router", context_router_node)
    builder.add_node("data_fetcher", partial(data_fetcher_node, pool=pool))
    builder.add_node("llm_agent", partial(unified_agent, llm=llm, retriever=retriever))
    builder.add_node("response_builder", response_builder)

    builder.set_entry_point("entity_extractor")

    builder.add_edge("entity_extractor", "hybrid_retriever")
    builder.add_edge("hybrid_retriever", "context_router")

    builder.add_conditional_edges(
        "context_router",
        lambda s: s.route_decision,
        {
            "faq_direct": "response_builder",
            "data_fetcher": "data_fetcher",
            "llm_agent": "llm_agent",
        },
    )

    builder.add_edge("data_fetcher", "llm_agent")
    builder.add_edge("llm_agent", "response_builder")
    builder.add_edge("response_builder", END)

    return builder.compile()
