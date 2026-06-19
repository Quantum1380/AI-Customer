"""用户中心相关请求/响应模型。"""
from typing import Optional

from pydantic import BaseModel, Field


class UserProfile(BaseModel):
    """用户个人资料。"""
    id: str
    name: str
    email: str
    phone: str = ""
    created_at: str = ""


class UserUpdate(BaseModel):
    """更新用户资料请求。"""
    name: Optional[str] = Field(None, min_length=1, max_length=128)
    phone: Optional[str] = Field(None, max_length=32)
    password: Optional[str] = Field(None, min_length=6, max_length=128)


class OrderItem(BaseModel):
    """订单简要信息。"""
    id: str
    status: str
    total_amount: float
    created_at: str


class OrderItemInfo(BaseModel):
    """订单商品明细。"""
    product_id: str
    product_name: str = ""
    quantity: int
    unit_price: float


class LogisticsInfo(BaseModel):
    """物流信息。"""
    tracking_number: str = ""
    carrier: str = ""
    status: str = ""
    current_location: str = ""
    estimated_delivery: str = ""


class OrderDetail(BaseModel):
    """订单详情（含物流和退款状态）。"""
    id: str
    status: str
    total_amount: float
    created_at: str
    address: str = ""
    logistics: Optional[LogisticsInfo] = None
    refund_status: Optional[str] = None
    items: list[OrderItemInfo] = []
