"""回复模板：按意图类型渲染结构化数据为纯文本。"""
from __future__ import annotations

from typing import Any

# ── 状态 emoji 映射 ──────────────────────────────────────────────────
STATUS_EMOJI: dict[str, str] = {
    "pending":    "⏳",
    "paid":       "✅",
    "processing": "🔄",
    "shipped":    "📦",
    "delivered":  "📬",
    "cancelled":  "❌",
    "refunded":   "💰",
}
STATUS_TEXT: dict[str, str] = {
    "pending":    "待付款",
    "paid":       "已付款",
    "processing": "处理中",
    "shipped":    "已发货",
    "delivered":  "已送达",
    "cancelled":  "已取消",
    "refunded":   "已退款",
}

LOGISTICS_STATUS_TEXT: dict[str, str] = {
    "in_transit":  "运输中",
    "delivered":   "已签收",
    "exception":   "异常",
}


def _fmt_order_list(rows: list[dict], user_name: str) -> str:
    """订单列表 → 可读文本。"""
    count = len(rows)
    lines = [f"{user_name}您好，您共有 {count} 笔订单：", ""]
    for r in rows[:10]:
        oid = r.get("id", "?")
        status = r.get("status", "")
        emoji = STATUS_EMOJI.get(status, "")
        text = STATUS_TEXT.get(status, status)
        amount = r.get("total_amount", 0)
        created = str(r.get("created_at", ""))[:10]
        lines.append(f"  {emoji} {oid} | {text} | ¥{amount} | {created}")
    lines.append("")
    lines.append("如需查看某笔订单的详情，请提供订单号。")
    return "\n".join(lines)


def _fmt_order_detail(row: dict, user_name: str) -> str:
    """订单详情 → 可读文本。"""
    oid = row.get("id", "?")
    status = row.get("status", "")
    emoji = STATUS_EMOJI.get(status, "")
    text = STATUS_TEXT.get(status, status)
    amount = row.get("total_amount", 0)
    created = str(row.get("created_at", ""))[:16]
    address = row.get("address", "")

    # 合并订单项
    items = []
    if isinstance(row.get("items"), list):
        items = row["items"]
    elif row.get("product_name"):
        items = [row]  # 单行展平的情况

    item_lines = ""
    for it in items:
        pn = it.get("product_name", "?")
        q = it.get("quantity", 1)
        up = it.get("unit_price", 0)
        item_lines += f"\n  · {pn} ×{q}  ¥{up}"

    return (
        f"{user_name}您好，订单 {oid} 详情如下：\n"
        f"\n"
        f"  状态：{emoji} {text}\n"
        f"  金额：¥{amount}\n"
        f"  商品：{item_lines}\n"
        f"  地址：{address}\n"
        f"  时间：{created}"
    )


def _fmt_logistics(row: dict, user_name: str) -> str:
    """物流信息 → 可读文本。"""
    oid = row.get("order_id", "?")
    order_status = row.get("order_status", "")
    carrier = row.get("carrier", "未知")
    tracking = row.get("tracking_number", "无")
    logistics_status = row.get("logistics_status", "未知")
    location = row.get("current_location", "未知")
    estimated = str(row.get("estimated_delivery", ""))[:10]
    status_text = LOGISTICS_STATUS_TEXT.get(logistics_status, logistics_status)

    return (
        f"{user_name}您好，订单 {oid} 的物流信息：\n"
        f"\n"
        f"  快递公司：{carrier}\n"
        f"  快递单号：{tracking}\n"
        f"  物流状态：{status_text}\n"
        f"  当前位置：{location}\n"
        f"  预计送达：{estimated}"
    )


def _fmt_refund(row: dict, user_name: str) -> str:
    """退款状态 → 可读文本。"""
    rid = row.get("refund_id", "?")
    oid = row.get("order_id", "?")
    status = row.get("status", "")
    amount = row.get("amount", 0)
    reason = row.get("reason", "无")
    processed = str(row.get("processed_at", ""))[:16]

    refund_status_map = {
        "pending": "审核中",
        "approved": "已通过",
        "rejected": "已拒绝",
        "completed": "已完成",
    }
    status_text = refund_status_map.get(status, status)

    return (
        f"{user_name}您好，订单 {oid} 的退款信息：\n"
        f"\n"
        f"  退款编号：{rid}\n"
        f"  退款金额：¥{amount}\n"
        f"  退款状态：{status_text}\n"
        f"  退款原因：{reason}\n"
        f"  处理时间：{processed}"
    )


def _fmt_products(rows: list[dict], user_name: str) -> str:
    """商品列表 → 可读文本。"""
    if not rows:
        return "抱歉，未找到匹配的商品。"
    lines = ["为您找到以下商品：", ""]
    for r in rows[:5]:
        name = r.get("name", "?")
        price = r.get("price", 0)
        stock = r.get("stock", 0)
        category = r.get("category", "")
        stock_info = f"库存{stock}件" if stock > 0 else "暂时缺货"
        lines.append(f"  🛍 {name} | ¥{price} | {category} | {stock_info}")
    return "\n".join(lines)


def render(
    intent: str,
    rows: list[dict[str, Any]],
    user_name: str,
    user_id: str,
    extracted_entities: dict[str, Any],
) -> str:
    """根据意图和数据渲染最终回复。"""
    order_id = extracted_entities.get("order_id", "")

    # ── 退款 ─────────────────────────────────────────────────────
    if intent == "refund":
        if order_id and rows:
            return _fmt_refund(rows[0], user_name)
        if not user_id:
            return "请先登录账户，或直接提供订单号（如 ORD-xxx），我来为您查询退款状态。"
        if rows:
            # 查到了订单列表（无订单号时先查订单让用户选）
            lines = ["请选择您要查询退款的订单：", ""]
            for r in rows[:5]:
                lines.append(f"  {r.get('id', '?')} | {STATUS_TEXT.get(r.get('status', ''), r.get('status', ''))} | ¥{r.get('total_amount', 0)}")
            lines.append("")
            lines.append("请提供订单号，我来查询该订单的退款状态。")
            return "\n".join(lines)
        return "请提供订单号（如 ORD-xxx），我来为您查询退款状态。"

    # ── 物流 ─────────────────────────────────────────────────────
    if intent == "logistics":
        if order_id and rows:
            return _fmt_logistics(rows[0], user_name)
        if not user_id:
            return "请先登录账户，或直接提供订单号和快递单号，我来为您查询物流信息。"
        if rows:
            # 有订单列表（通过订单列表间接查物流）
            lines = ["请选择您要查询物流的订单：", ""]
            for r in rows[:5]:
                lines.append(f"  {r.get('id', '?')} | {STATUS_TEXT.get(r.get('status', ''), r.get('status', ''))} | ¥{r.get('total_amount', 0)}")
            lines.append("")
            lines.append("请提供订单号，我来查询该订单的物流进度。")
            return "\n".join(lines)
        return "请提供订单号（如 ORD-xxx），我来为您查询物流进度。"

    # ── 订单查询 ─────────────────────────────────────────────────
    if intent == "order_query":
        if order_id and rows:
            return _fmt_order_detail(rows[0], user_name)
        if not user_id:
            return "请先登录账户，或直接提供订单号（如 ORD-xxx），我来为您查询订单详情。"
        if rows:
            return _fmt_order_list(rows, user_name)
        return f"{user_name}您好，您的账户暂无订单记录。如有疑问，请联系人工客服。"

    # ── 商品搜索 ─────────────────────────────────────────────────
    if intent == "product_search":
        return _fmt_products(rows, user_name)

    # ── 兜底 ─────────────────────────────────────────────────────
    return "抱歉，暂时无法处理您的问题，请尝试重新描述或联系人工客服。"
