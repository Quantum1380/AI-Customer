from __future__ import annotations
import asyncpg
import structlog
from datetime import date, datetime
from decimal import Decimal
from typing import Any

logger = structlog.get_logger()


def _row_to_dict(row) -> dict:
    """将 asyncpg 行转换为 dict，处理 Decimal/datetime/date 等不可 JSON 序列化的类型。"""
    d = dict(row)
    for k, v in d.items():
        if isinstance(v, Decimal):
            # 整数金额转 int，小数金额转 float
            d[k] = int(v) if v == v.to_integral_value() else float(v)
        elif isinstance(v, datetime):
            d[k] = v.isoformat()
        elif isinstance(v, date):
            d[k] = v.isoformat()
    return d


class SQLRetriever:
    def __init__(self, pool: asyncpg.Pool):
        self._pool = pool

    async def query(self, intent: str, entities: dict[str, Any]) -> list[dict]:
        handlers = {
            "order_query": self._query_order,
            "logistics": self._query_logistics,
            "refund": self._query_refund,
        }
        handler = handlers.get(intent)
        if not handler:
            return []
        return await handler(entities)

    async def _resolve_user_id(self, conn, entities: dict) -> str | None:
        """尝试从 entities 中解析 user_id：直接匹配 ID，或通过用户名查找。"""
        user_id = entities.get("user_id")
        if user_id:
            return user_id
        user_name = entities.get("user_name")
        if user_name:
            row = await conn.fetchrow(
                "SELECT id FROM users WHERE name = $1 LIMIT 1", user_name
            )
            if row:
                return row["id"]
        return None

    async def _query_order(self, entities: dict) -> list[dict]:
        order_id = entities.get("order_id")

        async with self._pool.acquire() as conn:
            user_id = await self._resolve_user_id(conn, entities)
            if not order_id and not user_id:
                return []

            if order_id:
                rows = await conn.fetch(
                    """
                    SELECT o.id, o.status, o.total_amount, o.created_at,
                           p.name AS product_name, oi.quantity, oi.unit_price
                    FROM orders o
                    JOIN order_items oi ON oi.order_id = o.id
                    JOIN products p ON p.id = oi.product_id
                    WHERE o.id = $1
                    LIMIT 20
                    """,
                    order_id,
                )
            else:
                rows = await conn.fetch(
                    """
                    SELECT id, status, total_amount, created_at
                    FROM orders
                    WHERE user_id = $1
                    ORDER BY created_at DESC
                    LIMIT 5
                    """,
                    user_id,
                )
        return [_row_to_dict(r) for r in rows]

    async def _query_logistics(self, entities: dict) -> list[dict]:
        order_id = entities.get("order_id")
        if not order_id:
            return []
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT tracking_number, carrier, status,
                       current_location, estimated_delivery, updated_at
                FROM logistics
                WHERE order_id = $1
                ORDER BY updated_at DESC
                LIMIT 1
                """,
                order_id,
            )
        return [_row_to_dict(r) for r in rows]

    async def _query_refund(self, entities: dict) -> list[dict]:
        order_id = entities.get("order_id")
        if not order_id:
            return []
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, status, amount, reason, created_at, processed_at
                FROM refunds
                WHERE order_id = $1
                ORDER BY created_at DESC
                LIMIT 5
                """,
                order_id,
            )
        return [_row_to_dict(r) for r in rows]
