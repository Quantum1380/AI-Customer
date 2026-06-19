"""实体提取器：纯规则匹配，零 API 调用，< 0.1ms。

职责收敛为「提取结构化实体」，不再判断意图或决定路由。
路由决策交给 context_router，由检索质量信号驱动。
"""
from __future__ import annotations

import re
from typing import Any

# ── 订单号正则 ───────────────────────────────────────────────────────
ORDER_ID_PATTERN = re.compile(r"ORD-\d{8}-[A-F0-9]{6}", re.IGNORECASE)


def extract_order_id(query: str) -> str | None:
    """从用户输入中提取订单号，如 ORD-20240601-001。"""
    m = ORDER_ID_PATTERN.search(query)
    return m.group(0) if m else None


def extract_entities(query: str) -> dict[str, Any]:
    """提取结构化实体，不判断意图。

    目前支持的实体类型：
      - order_id: 订单号（ORD-xxx 格式）

    Returns:
        dict，如 {"order_id": "ORD-20240601-001"}
    """
    entities: dict[str, Any] = {}

    order_id = extract_order_id(query)
    if order_id:
        entities["order_id"] = order_id

    return entities
