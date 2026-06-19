"""认证相关请求/响应模型。"""
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    """用户注册请求。"""
    name: str = Field(..., min_length=1, max_length=128, description="用户姓名")
    email: str = Field(..., max_length=256, description="邮箱")
    phone: str = Field(default="", max_length=32, description="手机号")
    password: str = Field(..., min_length=6, max_length=128, description="密码")


class LoginRequest(BaseModel):
    """用户登录请求。"""
    email: str = Field(..., description="邮箱")
    password: str = Field(..., description="密码")


class UserInfo(BaseModel):
    """公开用户信息。"""
    id: str
    name: str
    email: str
    phone: str = ""


class TokenResponse(BaseModel):
    """登录/注册返回的令牌。"""
    access_token: str
    token_type: str = "bearer"
    user: UserInfo
