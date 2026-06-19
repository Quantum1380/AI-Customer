from __future__ import annotations
from dataclasses import dataclass, field
from typing import Annotated, Any
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


@dataclass
class CustomerServiceState:
    """客服对话状态。"""

    # 对话消息（reducer 保证 append-only）
    messages: Annotated[list[BaseMessage], add_messages] = field(default_factory=list)

    # 请求元数据
    session_id: str = ""
    user_query: str = ""
    auth_user_id: str = ""
    auth_user_name: str = ""

    # 实体提取
    extracted_entities: dict[str, Any] = field(default_factory=dict)

    # 对话历史：从 DB 加载的最近 N 条消息
    # 每条: {"role": "user"|"assistant", "content": "..."}
    conversation_history: list[dict[str, str]] = field(default_factory=list)

    # 检索结果：每个 doc 含 {id, question, content, category, score, source_type}
    # source_type 为 "faq" 或 "product"
    retrieved_docs: list[dict[str, Any]] = field(default_factory=list)

    # 数据库查询结果（route_decision=data_fetcher 时填充）
    db_data: list[dict[str, Any]] = field(default_factory=list)

    # 路由决策: faq_direct | data_fetcher | llm_agent
    route_decision: str = ""

    # 生成结果
    raw_answer: str = ""
    final_response: str = ""

    # 控制流
    error: str = ""
    should_escalate: bool = False
