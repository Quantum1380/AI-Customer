"""LangGraph 节点：实体提取 → 混合检索 → 上下文路由 → 生成回复。

工作流：
  entity_extractor → hybrid_retriever → context_router
    ├─ faq_direct → response_builder
    ├─ data_fetcher → unified_agent → response_builder
    └─ llm_agent → response_builder
"""
from __future__ import annotations

import asyncpg
import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.graph.state import CustomerServiceState
from app.graph.tools import create_tools
from app.graph.entity_extractor import extract_entities
from app.retrieval.hybrid_retriever import HybridRetriever
from app.retrieval.sql_retriever import SQLRetriever
from app.monitoring.metrics import llm_call_counter, route_decision_counter

logger = structlog.get_logger()

# re-rank 后 top-1 分数达到此阈值则直接返回 FAQ 标准答案，跳过 LLM
FAQ_FAST_THRESHOLD = 0.85

UNIFIED_SYSTEM_PROMPT = """你是专业的电商客服助手。根据上下文信息和对话历史回答用户问题。

规则：
- 优先参考「相关FAQ」中的标准回答
- 如果提供了「数据库查询结果」，直接基于这些数据回答
- 你可以使用工具函数查询数据库获取实时信息
- 基于实际数据精确回答，不要编造不存在的信息
- 回答简洁友好，控制在 200 字以内
- 如果用户使用指代词（"那个"、"这个"、"它"、"那" 等），请根据「对话历史」推断所指的具体内容
- 对话历史中包含之前的问答，你可以从中提取上下文（如订单号、商品名）来理解用户的追问"""


# ── 实体提取 ────────────────────────────────────────────────────────

async def entity_extractor_node(state: CustomerServiceState) -> dict:
    """从用户输入中提取订单号等结构化实体。不判断意图。"""
    entities = extract_entities(state.user_query)
    logger.info("entity_extracted", entities=entities)
    return {"extracted_entities": entities}


# ── 混合检索 ────────────────────────────────────────────────────────

async def hybrid_retriever_node(
    state: CustomerServiceState,
    retriever: HybridRetriever,
) -> dict:
    """BM25 + Dense 双路检索 → RRF 融合 → Cross-encoder 重排序。"""
    docs = await retriever.retrieve(query=state.user_query, top_k=5)

    top_score = docs[0].get("rerank_score", 0) if docs else 0
    logger.info(
        "hybrid_retriever_done",
        query=state.user_query[:60],
        count=len(docs),
        top_score=round(top_score, 4),
        top_source=docs[0].get("source_type", "") if docs else "",
    )
    return {"retrieved_docs": docs}


# ── 上下文路由 ──────────────────────────────────────────────────────

async def context_router_node(state: CustomerServiceState) -> dict:
    """根据检索质量 + 实体信息决定后续路径。

    faq_direct  — top-1 是 FAQ 且分数 ≥ 0.85，直接返回标准答案
    data_fetcher — 有 order_id，先查数据库再交给 LLM
    llm_agent    — 其余情况，LLM 自主决策 + Tool Calling
    """
    docs = state.retrieved_docs
    entities = state.extracted_entities

    if (
        docs
        and docs[0].get("source_type") == "faq"
        and docs[0].get("rerank_score", 0) >= FAQ_FAST_THRESHOLD
    ):
        logger.info(
            "route_faq_direct",
            question=docs[0].get("question", "")[:60],
            score=round(docs[0].get("rerank_score", 0), 4),
        )
        route_decision_counter.labels(route="faq_direct").inc()
        return {
            "route_decision": "faq_direct",
            "raw_answer": docs[0].get("content", ""),
        }

    if entities.get("order_id"):
        logger.info("route_data_fetcher", order_id=entities["order_id"])
        route_decision_counter.labels(route="data_fetcher").inc()
        return {"route_decision": "data_fetcher"}

    logger.info("route_llm_agent")
    route_decision_counter.labels(route="llm_agent").inc()
    return {"route_decision": "llm_agent"}


# ── 数据库查询 ──────────────────────────────────────────────────────

async def data_fetcher_node(
    state: CustomerServiceState,
    pool: asyncpg.Pool,
) -> dict:
    """根据订单号查询订单详情、物流、退款数据。

    查到的数据存入 db_data，后续 unified_agent 直接使用，不需要再走 Tool Calling。
    """
    entities = state.extracted_entities
    order_id = entities.get("order_id", "")
    user_id = state.auth_user_id

    sql = SQLRetriever(pool)
    all_rows: list[dict] = []

    if order_id:
        all_rows.extend(await sql.query("order_query", entities))
        all_rows.extend(await sql.query("logistics", entities))
        all_rows.extend(await sql.query("refund", entities))
    elif user_id:
        all_rows.extend(await sql.query("order_query", {"user_id": user_id}))

    logger.info(
        "data_fetcher_done",
        order_id=order_id,
        user_id=user_id,
        row_count=len(all_rows),
    )
    return {"db_data": all_rows}


# ── LLM Agent ───────────────────────────────────────────────────────

async def unified_agent(
    state: CustomerServiceState,
    llm: ChatOpenAI,
    retriever: HybridRetriever,
) -> dict:
    """LLM 生成回答，支持 Tool Calling 自主查询数据库。

    上下文包含四部分：
    - conversation_history: 对话历史（最近 5 轮）
    - retrieved_docs: 混合检索召回的 FAQ / 商品
    - db_data: data_fetcher 预查询的结构化数据（可能为空）
    - auth_user: 当前登录用户身份
    """
    pool = retriever._sparse._pool  # type: ignore[attr-defined]
    tools = create_tools(
        pool,
        user_id=state.auth_user_id,
        user_name=state.auth_user_name,
    )
    llm_with_tools = llm.bind_tools(tools)

    context = ""

    if state.conversation_history:
        context += "对话历史：\n"
        for msg in state.conversation_history:
            role_label = "用户" if msg["role"] == "user" else "客服"
            context += f"{role_label}：{msg['content']}\n"
        context += "\n"

    if state.retrieved_docs:
        context += "相关参考信息：\n"
        for i, doc in enumerate(state.retrieved_docs, 1):
            source_type = doc.get("source_type", "")
            if source_type == "product":
                context += (
                    f"{i}. [商品] {doc.get('name', '')} | "
                    f"¥{doc.get('price', '')} | {doc.get('description', '')}\n"
                )
            else:
                context += (
                    f"{i}. [{doc.get('category', 'FAQ')}] "
                    f"{doc.get('content', '')}\n"
                )
        context += "\n"

    if state.db_data:
        context += f"数据库查询结果：\n{state.db_data}\n\n"

    if state.auth_user_id and state.auth_user_name:
        context += (
            f"当前认证用户：{state.auth_user_name}（ID: {state.auth_user_id}）。"
            f"用户说的「我」即指该用户。\n"
        )

    messages = [
        SystemMessage(content=UNIFIED_SYSTEM_PROMPT),
        HumanMessage(content=f"{context}用户问题：{state.user_query}"),
    ]

    resp = await llm_with_tools.ainvoke(messages)
    llm_call_counter.labels(node="unified_agent").inc()

    max_loops = 3
    for _ in range(max_loops):
        tool_calls = getattr(resp, "tool_calls", None)
        if not tool_calls:
            break

        messages.append(resp)

        for tc in tool_calls:
            tool_name = tc.get("name", "")
            tool_args = tc.get("args", {})
            tool_id = tc.get("id", "")

            tool_fn = next((t for t in tools if t.name == tool_name), None)
            if tool_fn is None:
                result = f"未知工具: {tool_name}"
            else:
                try:
                    result = await tool_fn.ainvoke(tool_args)
                    logger.info("tool_called", tool=tool_name, args=str(tool_args)[:200])
                except Exception as exc:
                    result = f"工具调用失败: {exc}"
                    logger.error("tool_error", tool=tool_name, error=str(exc))

            messages.append({"role": "tool", "tool_call_id": tool_id, "content": str(result)})

        resp = await llm_with_tools.ainvoke(messages)
        llm_call_counter.labels(node="unified_agent").inc()

    raw_answer = resp.content or "抱歉，我暂时无法处理您的问题，请联系人工客服。"
    logger.info("unified_agent_done", answer_len=len(raw_answer))

    return {"raw_answer": str(raw_answer)}


# ── 响应构建 ────────────────────────────────────────────────────────

async def response_builder(state: CustomerServiceState) -> dict:
    """格式化最终回复：错误处理、转人工提示、检索来源引用。"""
    answer = state.raw_answer

    if state.error:
        answer = "抱歉，系统暂时遇到问题，请稍后重试或联系人工客服。"
    elif state.should_escalate:
        answer = f"{answer}\n\n如需进一步帮助，正在为您转接人工客服..."
    elif state.retrieved_docs and state.route_decision != "faq_direct":
        sources = []
        for doc in state.retrieved_docs[:3]:
            source_type = doc.get("source_type", "")
            if source_type == "product":
                label = f"[商品] {doc.get('name', '')}"
            else:
                label = f"[{doc.get('category', 'FAQ')}] {doc.get('question', '')}"
            sources.append(label)
        if sources:
            answer += "\n\n📚 参考来源：" + " | ".join(sources)

    return {"final_response": answer}
