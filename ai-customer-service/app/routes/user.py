"""用户中心路由：个人资料 & 订单历史 & 收货地址。"""
import structlog
from fastapi import APIRouter, Depends, status, HTTPException

from app.dependencies import get_pool, get_current_user
from app.schemas.user import UserProfile, UserUpdate, OrderDetail, OrderItemInfo, LogisticsInfo
from app.schemas.address import AddressCreate, AddressUpdate, AddressResponse

logger = structlog.get_logger()
router = APIRouter(prefix="/user", tags=["user"])


@router.get(
    "/profile",
    response_model=UserProfile,
    summary="获取个人资料",
)
async def get_profile(
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
) -> UserProfile:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, name, email, phone, created_at FROM users WHERE id = $1",
            current_user["id"],
        )
    return UserProfile(
        id=row["id"],
        name=row["name"],
        email=row["email"],
        phone=row["phone"] or "",
        created_at=str(row["created_at"]),
    )


@router.put(
    "/profile",
    response_model=UserProfile,
    summary="更新个人资料",
)
async def update_profile(
    req: UserUpdate,
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
) -> UserProfile:
    from app.utils.security import hash_password

    async with pool.acquire() as conn:
        # 按需更新字段
        if req.name is not None:
            await conn.execute(
                "UPDATE users SET name = $1 WHERE id = $2",
                req.name, current_user["id"],
            )
        if req.phone is not None:
            await conn.execute(
                "UPDATE users SET phone = $1 WHERE id = $2",
                req.phone, current_user["id"],
            )
        if req.password is not None:
            pw_hash = hash_password(req.password)
            await conn.execute(
                "UPDATE users SET password_hash = $1 WHERE id = $2",
                pw_hash, current_user["id"],
            )

        row = await conn.fetchrow(
            "SELECT id, name, email, phone, created_at FROM users WHERE id = $1",
            current_user["id"],
        )

        logger.info("profile_updated", user_id=current_user["id"])

    return UserProfile(
        id=row["id"],
        name=row["name"],
        email=row["email"],
        phone=row["phone"] or "",
        created_at=str(row["created_at"]),
    )


@router.get(
    "/orders",
    response_model=list[OrderDetail],
    summary="查询我的订单",
)
async def get_my_orders(
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
) -> list[OrderDetail]:
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT o.id, o.status, o.total_amount, o.created_at, o.address,
                   l.tracking_number, l.carrier, l.status AS logistics_status,
                   l.current_location, l.estimated_delivery,
                   r.status AS refund_status
            FROM orders o
            LEFT JOIN logistics l ON l.order_id = o.id
            LEFT JOIN refunds r ON r.order_id = o.id
            WHERE o.user_id = $1
            ORDER BY o.created_at DESC
            LIMIT 50
            """,
            current_user["id"],
        )

    orders = []
    async with pool.acquire() as conn:
        for row in rows:
            logistics = None
            if row["tracking_number"]:
                logistics = LogisticsInfo(
                    tracking_number=row["tracking_number"] or "",
                    carrier=row["carrier"] or "",
                    status=row["logistics_status"] or "",
                    current_location=row["current_location"] or "",
                    estimated_delivery=str(row["estimated_delivery"]) if row["estimated_delivery"] else "",
                )

            # 查询订单商品明细
            item_rows = await conn.fetch(
                """
                SELECT oi.product_id, oi.quantity, oi.unit_price, p.name AS product_name
                FROM order_items oi
                LEFT JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = $1
                """,
                row["id"],
            )
            items = [
                OrderItemInfo(
                    product_id=ir["product_id"],
                    product_name=ir["product_name"] or "",
                    quantity=ir["quantity"],
                    unit_price=float(ir["unit_price"]),
                )
                for ir in item_rows
            ]

            orders.append(OrderDetail(
                id=row["id"],
                status=row["status"],
                total_amount=float(row["total_amount"]),
                created_at=str(row["created_at"]),
                address=row["address"] or "",
                logistics=logistics,
                refund_status=row["refund_status"],
                items=items,
            ))

    return orders


# ── 收货地址 CRUD ──────────────────────────────────────────────────────


@router.get(
    "/addresses",
    response_model=list[AddressResponse],
    summary="获取收货地址列表",
)
async def get_addresses(
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
) -> list[AddressResponse]:
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id, user_id, name, phone, province, city, district, detail, is_default, created_at
            FROM addresses
            WHERE user_id = $1
            ORDER BY is_default DESC, created_at DESC
            """,
            current_user["id"],
        )

    return [
        AddressResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            phone=row["phone"],
            province=row["province"],
            city=row["city"],
            district=row["district"],
            detail=row["detail"],
            is_default=row["is_default"],
            created_at=str(row["created_at"]),
        )
        for row in rows
    ]


@router.post(
    "/addresses",
    response_model=AddressResponse,
    status_code=status.HTTP_201_CREATED,
    summary="新增收货地址",
)
async def create_address(
    req: AddressCreate,
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
) -> AddressResponse:
    async with pool.acquire() as conn:
        # 如果设为默认，先取消其他默认
        if req.is_default:
            await conn.execute(
                "UPDATE addresses SET is_default = FALSE WHERE user_id = $1",
                current_user["id"],
            )

        row = await conn.fetchrow(
            """
            INSERT INTO addresses (user_id, name, phone, province, city, district, detail, is_default)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING id, user_id, name, phone, province, city, district, detail, is_default, created_at
            """,
            current_user["id"],
            req.name,
            req.phone,
            req.province,
            req.city,
            req.district,
            req.detail,
            req.is_default,
        )
        logger.info("address_created", user_id=current_user["id"], address_id=row["id"])

    return AddressResponse(
        id=row["id"],
        user_id=row["user_id"],
        name=row["name"],
        phone=row["phone"],
        province=row["province"],
        city=row["city"],
        district=row["district"],
        detail=row["detail"],
        is_default=row["is_default"],
        created_at=str(row["created_at"]),
    )


@router.put(
    "/addresses/{address_id}",
    response_model=AddressResponse,
    summary="更新收货地址",
)
async def update_address(
    address_id: int,
    req: AddressUpdate,
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
) -> AddressResponse:
    async with pool.acquire() as conn:
        existing = await conn.fetchrow(
            "SELECT id FROM addresses WHERE id = $1 AND user_id = $2",
            address_id,
            current_user["id"],
        )
        if not existing:
            raise HTTPException(status_code=404, detail="地址不存在")

        # 如果设为默认，先取消其他默认
        if req.is_default:
            await conn.execute(
                "UPDATE addresses SET is_default = FALSE WHERE user_id = $1",
                current_user["id"],
            )

        # 按需更新字段
        updates = []
        params = []
        idx = 1
        for field in ["name", "phone", "province", "city", "district", "detail", "is_default"]:
            val = getattr(req, field)
            if val is not None:
                updates.append(f"{field} = ${idx}")
                params.append(val)
                idx += 1

        if updates:
            params.append(address_id)
            await conn.execute(
                f"UPDATE addresses SET {', '.join(updates)} WHERE id = ${idx}",
                *params,
            )

        row = await conn.fetchrow(
            "SELECT id, user_id, name, phone, province, city, district, detail, is_default, created_at FROM addresses WHERE id = $1",
            address_id,
        )

    return AddressResponse(
        id=row["id"],
        user_id=row["user_id"],
        name=row["name"],
        phone=row["phone"],
        province=row["province"],
        city=row["city"],
        district=row["district"],
        detail=row["detail"],
        is_default=row["is_default"],
        created_at=str(row["created_at"]),
    )


@router.delete(
    "/addresses/{address_id}",
    summary="删除收货地址",
)
async def delete_address(
    address_id: int,
    current_user: dict = Depends(get_current_user),
    pool=Depends(get_pool),
):
    async with pool.acquire() as conn:
        result = await conn.execute(
            "DELETE FROM addresses WHERE id = $1 AND user_id = $2",
            address_id,
            current_user["id"],
        )
        if result == "DELETE 0":
            raise HTTPException(status_code=404, detail="地址不存在或无权操作")

        logger.info("address_deleted", user_id=current_user["id"], address_id=address_id)

    return {"message": "地址已删除"}
