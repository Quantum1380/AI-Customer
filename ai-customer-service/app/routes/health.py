from fastapi import APIRouter, Depends
from app.dependencies import get_app_state, AppState

router = APIRouter(tags=["ops"])


@router.get("/health", summary="健康检查")
async def health(app_state: AppState = Depends(get_app_state)) -> dict:
    try:
        async with app_state.pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        db_status = "ok"
    except Exception as exc:
        db_status = f"error: {exc}"

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "db": db_status,
    }
