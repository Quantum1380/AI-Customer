"""订单路由：创建订单（模拟支付）、退款申请、确认收货。"""
import uuid
from datetime import datetime, timezone

import structlog
from fastapi import APIRouter, Depends, status, HTTPException

from app.dependencies import get_pool, get_current_user
from app.schemas.order import (
    CreateOrderRequest,
    CreateOrderResponse,
    RefundRequest,
    RefundResponse,
)

logger = structlog.get_logger()
router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "",
    response_model=CreateOrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建订单（模拟支付成功）",
)
async def create_order(
    req: CreateOrderRequest,
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
) -> CreateOrderResponse:
    """创建订单并模拟支付成功，直接流转到 paid 状态。"""
    async with pool.acquire() as conn:
        # 1. 验证地址
        addr = await conn.fetchrow(
            "SELECT id, name, phone, province, city, district, detail FROM addresses WHERE id = $1 AND user_id = $2",
            req.address_id,
            current_user["id"],
        )
        if not addr:
            raise HTTPException(status_code=404, detail="收货地址不存在")

        # 2. 检查商品库存并计算总价
        total_amount = 0.0
        order_items = []
        for item in req.items:
            product = await conn.fetchrow(
                "SELECT id, name, price, stock FROM products WHERE id = $1",
                item.product_id,
            )
            if not product:
                raise HTTPException(status_code=404, detail=f"商品 {item.product_id} 不存在")
            if product["stock"] < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"商品 {product['name']} 库存不足（剩余 {product['stock']} 件）",
                )

            price = float(product["price"])
            subtotal = price * item.quantity
            total_amount += subtotal
            order_items.append({
                "product_id": item.product_id,
                "quantity": item.quantity,
                "unit_price": price,
            })

        # 3. 生成订单
        order_id = "ORD-" + datetime.now(timezone.utc).strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:6].upper()
        address_str = f"{addr['province']}{addr['city']}{addr['district']} {addr['detail']}（{addr['name']} {addr['phone']}）"
        note = req.note or ""

        await conn.execute(
            """
            INSERT INTO orders (id, user_id, status, total_amount, address, created_at, updated_at)
            VALUES ($1, $2, 'paid', $3, $4, NOW(), NOW())
            """,
            order_id,
            current_user["id"],
            total_amount,
            f"{address_str}\n备注: {note}" if note else address_str,
        )

        # 4. 写入订单明细 & 扣减库存
        for oi in order_items:
            await conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                VALUES ($1, $2, $3, $4)
                """,
                order_id,
                oi["product_id"],
                oi["quantity"],
                oi["unit_price"],
            )
            await conn.execute(
                "UPDATE products SET stock = stock - $1 WHERE id = $2",
                oi["quantity"],
                oi["product_id"],
            )

        logger.info("order_created", user_id=current_user["id"], order_id=order_id, amount=total_amount)

    return CreateOrderResponse(
        order_id=order_id,
        status="paid",
        total_amount=round(total_amount, 2),
        message="下单成功！模拟支付已完成，订单处理中。",
    )


@router.post(
    "/{order_id}/confirm-receipt",
    summary="确认收货",
)
async def confirm_receipt(
    order_id: str,
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
):
    """用户确认收货，将订单状态改为 delivered。"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, status FROM orders WHERE id = $1 AND user_id = $2",
            order_id,
            current_user["id"],
        )
        if not row:
            raise HTTPException(status_code=404, detail="订单不存在")
        if row["status"] != "shipped":
            raise HTTPException(status_code=400, detail=f"当前订单状态（{row['status']}）不允许确认收货")

        await conn.execute(
            "UPDATE orders SET status = 'delivered', updated_at = NOW() WHERE id = $1",
            order_id,
        )
        logger.info("order_delivered", user_id=current_user["id"], order_id=order_id)

    return {"message": "确认收货成功", "order_id": order_id, "status": "delivered"}


@router.post(
    "/{order_id}/refund",
    response_model=RefundResponse,
    summary="申请退款",
)
async def request_refund(
    order_id: str,
    req: RefundRequest,
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
) -> RefundResponse:
    """对订单申请退款。"""
    async with pool.acquire() as conn:
        order = await conn.fetchrow(
            "SELECT id, status, total_amount FROM orders WHERE id = $1 AND user_id = $2",
            order_id,
            current_user["id"],
        )
        if not order:
            raise HTTPException(status_code=404, detail="订单不存在")

        # 允许退款的订单状态
        refundable = {"paid", "processing", "shipped", "delivered"}
        if order["status"] not in refundable:
            raise HTTPException(
                status_code=400,
                detail=f"当前订单状态（{order['status']}）不支持退款",
            )

        # 检查是否已有退款
        existing = await conn.fetchval(
            "SELECT id FROM refunds WHERE order_id = $1", order_id
        )
        if existing:
            raise HTTPException(status_code=400, detail="该订单已有退款申请")

        # 创建退款记录
        refund_id = await conn.fetchval(
            """
            INSERT INTO refunds (order_id, status, amount, reason, created_at)
            VALUES ($1, 'pending', $2, $3, NOW())
            RETURNING id
            """,
            order_id,
            float(order["total_amount"]),
            req.reason,
        )

        # 自动审核通过（模拟）
        await conn.execute(
            "UPDATE refunds SET status = 'approved', processed_at = NOW() WHERE id = $1",
            refund_id,
        )
        # 订单状态改为 refunded
        await conn.execute(
            "UPDATE orders SET status = 'refunded', updated_at = NOW() WHERE id = $1",
            order_id,
        )
        logger.info("order_refunded", user_id=current_user["id"], order_id=order_id, refund_id=refund_id)

    return RefundResponse(
        refund_id=refund_id,
        order_id=order_id,
        status="approved",
        amount=float(order["total_amount"]),
        reason=req.reason,
        message="退款申请已提交并审核通过（模拟），款项将在3-5个工作日退回。",
    )
