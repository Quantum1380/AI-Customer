import time
import uuid
import structlog
from fastapi import APIRouter, Depends, Request, status
from langchain_core.messages import HumanMessage

from app.dependencies import get_app_state, AppState, get_pool
from app.schemas.chat import ChatRequest, ChatResponse
from app.graph.state import CustomerServiceState
from app.memory.session_store import SessionStore
from app.monitoring.metrics import request_counter

logger = structlog.get_logger()
router = APIRouter(tags=["chat"])


async def _try_get_current_user(request: Request) -> dict | None:
    """尝试从 JWT 获取当前用户，未登录返回 None（不阻塞请求）。"""
    try:
        from app.utils.security import decode_access_token
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
        token = auth_header[len("Bearer "):]
        payload = decode_access_token(token)
        pool = request.app.state.app_state.pool
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, name FROM users WHERE id = $1", payload["sub"]
            )
        if row:
            return {"id": row["id"], "name": row["name"]}
    except Exception:
        pass
    return None


@router.post(
    "/chat",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="智能客服对话",
    description="基于 LangGraph 混合检索 RAG 的智能客服接口（可选 JWT 认证，登录后自动关联用户订单）",
)
async def chat(
    req: ChatRequest,
    request: Request,
    app_state: AppState = Depends(get_app_state),
) -> ChatResponse:
    session_id = req.session_id or str(uuid.uuid4())
    start = time.perf_counter()
    log = logger.bind(session_id=session_id, query=req.message[:80])

    # 尝试获取认证用户（未登录也不报错）
    auth_user = await _try_get_current_user(request)

    # ── 加载对话历史 ─────────────────────────────────────────────
    pool = request.app.state.app_state.pool
    store = SessionStore(pool)
    history = await store.get_history(session_id)

    try:
        initial_state = CustomerServiceState(
            messages=[HumanMessage(content=req.message)],
            session_id=session_id,
            user_query=req.message,
            auth_user_id=auth_user["id"] if auth_user else "",
            auth_user_name=auth_user["name"] if auth_user else "",
            conversation_history=history,
        )

        result = await app_state.graph.ainvoke(initial_state)

        elapsed_ms = (time.perf_counter() - start) * 1000
        request_counter.labels(method="POST", endpoint="/v1/chat", status=200).inc()

        # 从 retrieved_docs 收集检索来源
        docs = result.get("retrieved_docs", [])
        retrieval_sources = list({d.get("source_type", "") for d in docs if d.get("source_type")})

        log.info(
            "chat_success",
            elapsed_ms=round(elapsed_ms, 1),
            route=result.get("route_decision", ""),
            sources=retrieval_sources,
        )

        # ── 持久化对话（用户消息 + AI 回复）────────────────────
        final_response = result.get("final_response", "")
        await store.save_message(session_id, "user", req.message)
        await store.save_message(session_id, "assistant", final_response)

        return ChatResponse(
            answer=final_response,
            session_id=session_id,
            route=result.get("route_decision", ""),
            retrieval_sources=retrieval_sources,
            latency_ms=round(elapsed_ms, 1),
        )

    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        request_counter.labels(method="POST", endpoint="/v1/chat", status=500).inc()
        log.error("chat_failed", error=str(exc), elapsed_ms=round(elapsed_ms, 1))
        raise


# ── 会话管理 API ──────────────────────────────────────────────────────

@router.get(
    "/conversations",
    summary="列出会话",
    description="返回最近活跃的会话列表及其摘要信息",
)
async def list_conversations(
    request: Request,
    pool=Depends(get_pool),
):
    store = SessionStore(pool)
    sessions = await store.list_sessions(limit=20)
    return {"sessions": sessions, "count": len(sessions)}


@router.get(
    "/conversations/{session_id}",
    summary="获取会话历史",
    description="返回指定会话的完整消息记录",
)
async def get_conversation(
    session_id: str,
    request: Request,
    pool=Depends(get_pool),
):
    store = SessionStore(pool)
    history = await store.get_history(session_id, max_messages=200)
    return {
        "session_id": session_id,
        "messages": history,
        "count": len(history),
    }


@router.delete(
    "/conversations/{session_id}",
    summary="删除会话",
    description="删除指定会话的全部消息记录",
)
async def delete_conversation(
    session_id: str,
    request: Request,
    pool=Depends(get_pool),
):
    store = SessionStore(pool)
    await store.delete_session(session_id)
    logger.info("conversation_deleted", session_id=session_id[:20])
    return {"message": "会话已删除", "session_id": session_id}
