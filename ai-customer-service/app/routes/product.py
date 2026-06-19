"""商品路由：商品列表 & 商品详情。"""
import structlog
from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.dependencies import get_pool
from app.schemas.product import ProductBrief, ProductDetail, ProductListResponse

logger = structlog.get_logger()
router = APIRouter(prefix="/products", tags=["products"])


@router.get(
    "",
    response_model=ProductListResponse,
    summary="商品列表",
)
async def list_products(
    category: Optional[str] = Query(None, description="商品分类"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    pool=Depends(get_pool),
) -> ProductListResponse:
    """分页查询商品列表，支持按分类筛选和名称搜索。"""
    conditions = []
    params = []
    idx = 1

    if category:
        conditions.append(f"category = ${idx}")
        params.append(category)
        idx += 1

    if search:
        conditions.append(f"name ILIKE ${idx}")
        params.append(f"%{search}%")
        idx += 1

    where = " AND ".join(conditions) if conditions else "TRUE"

    # 查总数
    count_sql = f"SELECT COUNT(*) FROM products WHERE {where}"
    async with pool.acquire() as conn:
        total = await conn.fetchval(count_sql, *params)

        offset = (page - 1) * page_size
        list_sql = f"""
            SELECT id, name, description, price, category, stock
            FROM products
            WHERE {where}
            ORDER BY created_at DESC
            LIMIT ${idx} OFFSET ${idx + 1}
        """
        rows = await conn.fetch(list_sql, *params, page_size, offset)

    items = [
        ProductBrief(
            id=row["id"],
            name=row["name"],
            price=float(row["price"]),
            category=row["category"],
            stock=row["stock"],
            description=row["description"] or "",
        )
        for row in rows
    ]

    return ProductListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/{product_id}",
    response_model=ProductDetail,
    summary="商品详情",
)
async def get_product(
    product_id: str,
    pool=Depends(get_pool),
) -> ProductDetail:
    """根据商品 ID 获取商品详情。"""
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, name, description, price, category, stock, created_at FROM products WHERE id = $1",
            product_id,
        )
    if not row:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")

    return ProductDetail(
        id=row["id"],
        name=row["name"],
        description=row["description"] or "",
        price=float(row["price"]),
        category=row["category"],
        stock=row["stock"],
        created_at=str(row["created_at"]),
    )
