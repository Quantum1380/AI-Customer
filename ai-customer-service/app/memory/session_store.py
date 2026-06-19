"""对话消息存储层：PostgreSQL 持久化，按 session_id 管理。

支持：
- 保存单条消息
- 按时间顺序加载最近 N 条历史
- 删除整个会话
"""
from __future__ import annotations

import asyncpg
import structlog

logger = structlog.get_logger()

MAX_HISTORY_MESSAGES = 10  # 默认保留最近 10 条（5 轮对话）


class SessionStore:
    """对话消息持久化存储。"""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def save_message(
        self, session_id: str, role: str, content: str
    ) -> None:
        """保存一条对话消息。

        Args:
            session_id: 会话 ID
            role: "user" 或 "assistant"
            content: 消息内容
        """
        if not content.strip():
            return
        try:
            async with self._pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO conversation_messages (session_id, role, content)
                    VALUES ($1, $2, $3)
                    """,
                    session_id, role, content,
                )
        except Exception as exc:
            logger.error(
                "session_store_save_error",
                session_id=session_id,
                role=role,
                error=str(exc),
            )

    async def get_history(
        self, session_id: str, max_messages: int = MAX_HISTORY_MESSAGES
    ) -> list[dict[str, str]]:
        """加载会话最近 N 条消息，按时间升序返回。

        Args:
            session_id: 会话 ID
            max_messages: 最多返回条数

        Returns:
            [{"role": "user", "content": "..."}, ...]
        """
        try:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT role, content
                    FROM (
                        SELECT role, content, created_at
                        FROM conversation_messages
                        WHERE session_id = $1
                        ORDER BY created_at DESC
                        LIMIT $2
                    ) sub
                    ORDER BY created_at ASC
                    """,
                    session_id, max_messages,
                )
            return [{"role": r["role"], "content": r["content"]} for r in rows]
        except Exception as exc:
            logger.error(
                "session_store_load_error",
                session_id=session_id,
                error=str(exc),
            )
            return []

    async def delete_session(self, session_id: str) -> None:
        """删除指定会话的全部消息。

        Args:
            session_id: 会话 ID
        """
        try:
            async with self._pool.acquire() as conn:
                await conn.execute(
                    "DELETE FROM conversation_messages WHERE session_id = $1",
                    session_id,
                )
            logger.info(
                "session_deleted",
                session_id=session_id,
            )
        except Exception as exc:
            logger.error(
                "session_store_delete_error",
                session_id=session_id,
                error=str(exc),
            )

    async def list_sessions(self, limit: int = 20) -> list[dict]:
        """列出最近活跃的会话及其首条消息摘要。

        Returns:
            [{"session_id": "...", "first_message": "...", "message_count": N, "last_active": "..."}, ...]
        """
        try:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT
                        session_id,
                        MIN(created_at) AS first_active,
                        MAX(created_at) AS last_active,
                        COUNT(*)::int AS message_count,
                        (SELECT content FROM conversation_messages m2
                         WHERE m2.session_id = cm.session_id
                         ORDER BY created_at ASC LIMIT 1) AS first_message
                    FROM conversation_messages cm
                    GROUP BY session_id
                    ORDER BY MAX(created_at) DESC
                    LIMIT $1
                    """,
                    limit,
                )
            return [
                {
                    "session_id": r["session_id"],
                    "first_message": r["first_message"][:100] if r["first_message"] else "",
                    "message_count": r["message_count"],
                    "first_active": r["first_active"].isoformat() if r["first_active"] else "",
                    "last_active": r["last_active"].isoformat() if r["last_active"] else "",
                }
                for r in rows
            ]
        except Exception as exc:
            logger.error("session_store_list_error", error=str(exc))
            return []
