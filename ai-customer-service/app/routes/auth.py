"""认证路由：注册 & 登录。"""
import uuid

import structlog
from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.dependencies import get_pool, get_current_user
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserInfo
from app.utils.security import hash_password, verify_password, create_access_token

logger = structlog.get_logger()
router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="用户注册",
)
async def register(
    req: RegisterRequest,
    pool=Depends(get_pool),
) -> TokenResponse:
    async with pool.acquire() as conn:
        # 检查邮箱是否已注册
        existing = await conn.fetchval(
            "SELECT id FROM users WHERE email = $1", req.email
        )
        if existing:
            return JSONResponse(
                status_code=status.HTTP_409_CONFLICT,
                content={"detail": "该邮箱已被注册"},
            )

        # 生成用户 ID
        user_id = "U-" + uuid.uuid4().hex[:12]
        password_hash = hash_password(req.password)

        await conn.execute(
            """
            INSERT INTO users (id, name, email, phone, password_hash)
            VALUES ($1, $2, $3, $4, $5)
            """,
            user_id,
            req.name,
            req.email,
            req.phone,
            password_hash,
        )

        logger.info("user_registered", user_id=user_id, email=req.email)

    token = create_access_token(user_id)
    return TokenResponse(
        access_token=token,
        user=UserInfo(id=user_id, name=req.name, email=req.email, phone=req.phone),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="用户登录",
)
async def login(
    req: LoginRequest,
    pool=Depends(get_pool),
) -> TokenResponse:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, name, email, phone, password_hash FROM users WHERE email = $1",
            req.email,
        )
        if not row:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "邮箱或密码错误"},
            )

        stored_hash = row["password_hash"]
        if not stored_hash or not verify_password(req.password, stored_hash):
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "邮箱或密码错误"},
            )

        logger.info("user_logged_in", user_id=row["id"])

    token = create_access_token(row["id"])
    return TokenResponse(
        access_token=token,
        user=UserInfo(
            id=row["id"], name=row["name"], email=row["email"], phone=row["phone"] or ""
        ),
    )


@router.get(
    "/me",
    response_model=UserInfo,
    summary="获取当前登录用户信息",
)
async def me(current_user: dict = Depends(get_current_user)):
    """通过 JWT 令牌获取当前用户基本信息。"""
    return UserInfo(
        id=current_user["id"],
        name=current_user["name"],
        email=current_user["email"],
        phone=current_user.get("phone") or "",
    )
