from pydantic import BaseModel, Field
from typing import Optional


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="用户消息")
    session_id: Optional[str] = Field(None, description="会话 ID，用于追踪对话上下文")


class ChatResponse(BaseModel):
    answer: str = Field(..., description="客服回答")
    session_id: str = Field(..., description="会话 ID")
    route: str = Field(
        ...,
        description="路由决策: faq_direct（FAQ直接命中）| data_fetcher（数据库查询）| llm_agent（LLM自主决策）",
    )
    retrieval_sources: list[str] = Field(
        default_factory=list,
        description="检索来源列表，如 ['faq', 'product']",
    )
    latency_ms: float = Field(..., description="处理耗时（毫秒）")
