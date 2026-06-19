"""LLM Tool Calling 工具函数：查询数据库。"""
from __future__ import annotations
import asyncpg
import structlog
from datetime import date, datetime
from decimal import Decimal
from langchain_core.tools import tool

logger = structlog.get_logger()


def _row_to_dict(row) -> dict:
    """将 asyncpg 行转换为 JSON 可序列化的 dict。"""
    d = dict(row)
    for k, v in d.items():
        if isinstance(v, Decimal):
            d[k] = int(v) if v == v.to_integral_value() else float(v)
        elif isinstance(v, datetime):
            d[k] = v.isoformat()
        elif isinstance(v, date):
            d[k] = v.isoformat()
    return d


def create_tools(pool: asyncpg.Pool, user_id: str = "", user_name: str = ""):
    """创建绑定到当前数据库连接池和用户身份的工具列表。"""

    async def _resolve_user(conn) -> str | None:
        """根据认证信息解析 user_id。"""
        if user_id:
            return user_id
        if user_name:
            row = await conn.fetchrow(
                "SELECT id FROM users WHERE name = $1 LIMIT 1", user_name
            )
            if row:
                return row["id"]
        return None

    @tool
    async def search_orders(order_id: str = "") -> str:
        """查询订单信息。不传 order_id 则返回当前用户的最近订单列表；传 order_id 则查特定订单详情（含商品明细）。"""
        async with pool.acquire() as conn:
            uid = await _resolve_user(conn)
            if order_id:
                rows = await conn.fetch(
                    """
                    SELECT o.id, o.status, o.total_amount, o.created_at, o.address,
                           p.name AS product_name, oi.quantity, oi.unit_price
                    FROM orders o
                    JOIN order_items oi ON oi.order_id = o.id
                    JOIN products p ON p.id = oi.product_id
                    WHERE o.id = $1
                    LIMIT 20
                    """,
                    order_id,
                )
            elif uid:
                rows = await conn.fetch(
                    """
                    SELECT id, status, total_amount, created_at, address
                    FROM orders
                    WHERE user_id = $1
                    ORDER BY created_at DESC
                    LIMIT 5
                    """,
                    uid,
                )
            else:
                return "无法确定用户身份，请让用户提供订单号。"
        if not rows:
            return "未找到相关订单。"
        results = [_row_to_dict(r) for r in rows]
        logger.info("tool_search_orders", count=len(results))
        return str(results)

    @tool
    async def track_logistics(order_id: str) -> str:
        """查询指定订单的物流/配送信息，需要提供订单号（如 ORD-xxx）。"""
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT o.id AS order_id, o.status AS order_status,
                       l.tracking_number, l.carrier, l.status AS logistics_status,
                       l.current_location, l.estimated_delivery, l.updated_at
                FROM orders o
                LEFT JOIN logistics l ON l.order_id = o.id
                WHERE o.id = $1
                LIMIT 1
                """,
                order_id,
            )
        if not rows:
            return f"未找到订单 {order_id}。"
        result = _row_to_dict(rows[0])
        logger.info("tool_track_logistics", order_id=order_id)
        return str(result)

    @tool
    async def check_refund(order_id: str) -> str:
        """查询指定订单的退款状态，需要提供订单号（如 ORD-xxx）。"""
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT r.id AS refund_id, r.status, r.amount, r.reason,
                       r.created_at, r.processed_at,
                       o.status AS order_status, o.total_amount
                FROM refunds r
                JOIN orders o ON o.id = r.order_id
                WHERE r.order_id = $1
                ORDER BY r.created_at DESC
                LIMIT 5
                """,
                order_id,
            )
        if not rows:
            return f"未找到订单 {order_id} 的退款记录。"
        results = [_row_to_dict(r) for r in rows]
        logger.info("tool_check_refund", order_id=order_id)
        return str(results)

    @tool
    async def search_products(keyword: str = "", category: str = "") -> str:
        """搜索商品。可按关键词搜索商品名称，或按分类（数码/鞋类/家电/配件/食品）浏览。"""
        async with pool.acquire() as conn:
            conditions = []
            params = []
            idx = 1
            if keyword:
                conditions.append(f"name ILIKE ${idx}")
                params.append(f"%{keyword}%")
                idx += 1
            if category:
                conditions.append(f"category = ${idx}")
                params.append(category)
                idx += 1
            where = " AND ".join(conditions) if conditions else "TRUE"
            rows = await conn.fetch(
                f"""
                SELECT id, name, description, price, category, stock
                FROM products
                WHERE {where}
                ORDER BY created_at DESC
                LIMIT 10
                """,
                *params,
            )
        if not rows:
            return "未找到匹配的商品。"
        results = [_row_to_dict(r) for r in rows]
        logger.info("tool_search_products", count=len(results))
        return str(results)

    return [search_orders, track_logistics, check_refund, search_products]
