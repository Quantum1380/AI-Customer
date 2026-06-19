"""订单相关请求/响应模型。"""
from typing import Optional

from pydantic import BaseModel, Field


class OrderItemRequest(BaseModel):
    """下单商品项。"""
    product_id: str = Field(..., description="商品ID")
    quantity: int = Field(..., ge=1, description="数量")


class CreateOrderRequest(BaseModel):
    """创建订单请求。"""
    items: list[OrderItemRequest] = Field(..., min_length=1)
    address_id: int = Field(..., description="收货地址ID")
    note: str = Field("", description="订单备注")


class CreateOrderResponse(BaseModel):
    """创建订单响应。"""
    order_id: str
    status: str
    total_amount: float
    message: str


class RefundRequest(BaseModel):
    """退款申请请求。"""
    reason: str = Field(..., min_length=1, description="退款原因")


class RefundResponse(BaseModel):
    """退款申请响应。"""
    refund_id: int
    order_id: str
    status: str
    amount: float
    reason: str
    message: str
