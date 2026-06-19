"""收货地址相关请求/响应模型。"""
from typing import Optional

from pydantic import BaseModel, Field


class AddressBase(BaseModel):
    """地址基础字段。"""
    name: str = Field(..., min_length=1, max_length=64, description="收货人姓名")
    phone: str = Field(..., min_length=1, max_length=32, description="收货人电话")
    province: str = Field(..., min_length=1, max_length=64)
    city: str = Field(..., min_length=1, max_length=64)
    district: str = Field(..., min_length=1, max_length=64)
    detail: str = Field(..., min_length=1, description="详细地址")
    is_default: bool = Field(False, description="是否默认地址")


class AddressCreate(AddressBase):
    """创建地址请求。"""
    pass


class AddressUpdate(BaseModel):
    """更新地址请求（所有字段可选）。"""
    name: Optional[str] = Field(None, min_length=1, max_length=64)
    phone: Optional[str] = Field(None, min_length=1, max_length=32)
    province: Optional[str] = Field(None, min_length=1, max_length=64)
    city: Optional[str] = Field(None, min_length=1, max_length=64)
    district: Optional[str] = Field(None, min_length=1, max_length=64)
    detail: Optional[str] = Field(None, min_length=1)
    is_default: Optional[bool] = None


class AddressResponse(AddressBase):
    """地址响应。"""
    id: int
    user_id: str
    created_at: str = ""
