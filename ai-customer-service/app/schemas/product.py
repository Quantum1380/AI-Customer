"""商品相关请求/响应模型。"""
from typing import Optional

from pydantic import BaseModel, Field


class ProductBrief(BaseModel):
    """商品列表项。"""
    id: str
    name: str
    price: float
    category: str
    stock: int
    description: str = ""


class ProductDetail(BaseModel):
    """商品详情。"""
    id: str
    name: str
    description: str = ""
    price: float
    category: str
    stock: int
    created_at: str = ""


class ProductListResponse(BaseModel):
    """商品列表响应。"""
    items: list[ProductBrief]
    total: int
    page: int = 1
    page_size: int = 20
