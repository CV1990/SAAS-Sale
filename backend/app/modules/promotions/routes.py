"""
Promotions API router.

All endpoints require tenant context (passed via X-Tenant-ID header or
extracted from the JWT; here we use a simple dependency placeholder).
"""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from .models import PromotionStatus
from .schemas import (
    EvaluateOrderRequest,
    EvaluateOrderResponse,
    PaginatedPromotions,
    PromotionAnalytics,
    PromotionApplicationRead,
    PromotionCreate,
    PromotionRead,
    PromotionUpdate,
    SimulatePromotionRequest,
    SimulatePromotionResponse,
)
from .service import PromotionService

router = APIRouter(prefix="/promotions", tags=["Promotions"])


# ---------------------------------------------------------------------------
# Dependency helpers (replace with your real auth/tenant resolution)
# ---------------------------------------------------------------------------


async def get_tenant_id(
    x_tenant_id: int = Query(..., alias="tenant_id", description="Tenant ID"),
) -> int:
    """Resolve the tenant from query param (swap for JWT extraction in production)."""
    return x_tenant_id


async def get_current_user_id() -> Optional[int]:
    """Placeholder for current user. Swap for real JWT dependency."""
    return None


def get_service(db: AsyncSession = Depends(get_db)) -> PromotionService:
    return PromotionService(db)


# ---------------------------------------------------------------------------
# CRUD endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/",
    response_model=PromotionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new promotion",
)
async def create_promotion(
    data: PromotionCreate,
    tenant_id: int = Depends(get_tenant_id),
    current_user_id: Optional[int] = Depends(get_current_user_id),
    service: PromotionService = Depends(get_service),
) -> PromotionRead:
    promo = await service.create_promotion(tenant_id, data, created_by=current_user_id)
    return PromotionRead.model_validate(promo)


@router.get(
    "/",
    response_model=PaginatedPromotions,
    summary="List promotions with optional status filter",
)
async def list_promotions(
    tenant_id: int = Depends(get_tenant_id),
    status_filter: Optional[PromotionStatus] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: PromotionService = Depends(get_service),
) -> PaginatedPromotions:
    return await service.list_promotions(
        tenant_id=tenant_id,
        status=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{promotion_id}",
    response_model=PromotionRead,
    summary="Get a single promotion with all nested detail",
)
async def get_promotion(
    promotion_id: int,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> PromotionRead:
    promo = await service.get_promotion(promotion_id, tenant_id)
    if not promo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    return PromotionRead.model_validate(promo)


@router.patch(
    "/{promotion_id}",
    response_model=PromotionRead,
    summary="Partially update a promotion",
)
async def update_promotion(
    promotion_id: int,
    data: PromotionUpdate,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> PromotionRead:
    promo = await service.update_promotion(promotion_id, tenant_id, data)
    if not promo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    return PromotionRead.model_validate(promo)


@router.delete(
    "/{promotion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a promotion",
)
async def delete_promotion(
    promotion_id: int,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> None:
    deleted = await service.delete_promotion(promotion_id, tenant_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")


# ---------------------------------------------------------------------------
# Status transition endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/{promotion_id}/activate",
    response_model=PromotionRead,
    summary="Activate a draft or paused promotion",
)
async def activate_promotion(
    promotion_id: int,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> PromotionRead:
    promo = await service.activate_promotion(promotion_id, tenant_id)
    if not promo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    return PromotionRead.model_validate(promo)


@router.post(
    "/{promotion_id}/pause",
    response_model=PromotionRead,
    summary="Pause an active promotion",
)
async def pause_promotion(
    promotion_id: int,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> PromotionRead:
    promo = await service.pause_promotion(promotion_id, tenant_id)
    if not promo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    return PromotionRead.model_validate(promo)


@router.post(
    "/{promotion_id}/cancel",
    response_model=PromotionRead,
    summary="Cancel a promotion permanently",
)
async def cancel_promotion(
    promotion_id: int,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> PromotionRead:
    promo = await service.cancel_promotion(promotion_id, tenant_id)
    if not promo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    return PromotionRead.model_validate(promo)


# ---------------------------------------------------------------------------
# Engine endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/evaluate",
    response_model=EvaluateOrderResponse,
    summary="Evaluate all active promotions for an order (preview, no side effects)",
)
async def evaluate_order(
    request: EvaluateOrderRequest,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> EvaluateOrderResponse:
    """
    Run the promotions engine against an order payload.
    This is a read-only preview — no usage counters are incremented.
    Use /apply to record actual application.
    """
    return await service.evaluate_order(tenant_id, request)


@router.post(
    "/apply/{order_id}",
    response_model=EvaluateOrderResponse,
    summary="Apply and record promotions for a confirmed order",
)
async def apply_promotions(
    order_id: int,
    request: EvaluateOrderRequest,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> EvaluateOrderResponse:
    """
    Evaluate promotions AND persist PromotionApplication records,
    incrementing usage counters. Call this when an order is confirmed.
    """
    return await service.apply_promotions_to_order(
        tenant_id=tenant_id,
        order_id=order_id,
        customer_id=request.customer_id,
        request=request,
    )


@router.post(
    "/simulate",
    response_model=SimulatePromotionResponse,
    summary="Simulate a specific promotion against sample orders",
)
async def simulate_promotion(
    request: SimulatePromotionRequest,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> SimulatePromotionResponse:
    """
    Batch-test a promotion against a list of sample order payloads.
    Useful for QA and business analysis before activating.
    """
    try:
        return await service.simulate_promotion(tenant_id, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


# ---------------------------------------------------------------------------
# Analytics endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/{promotion_id}/analytics",
    response_model=PromotionAnalytics,
    summary="Get usage analytics for a promotion",
)
async def get_analytics(
    promotion_id: int,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
) -> PromotionAnalytics:
    analytics = await service.get_promotion_analytics(promotion_id, tenant_id)
    if not analytics:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")
    return analytics


@router.get(
    "/{promotion_id}/applications",
    response_model=List[PromotionApplicationRead],
    summary="List all order applications for a promotion",
)
async def list_applications(
    promotion_id: int,
    tenant_id: int = Depends(get_tenant_id),
    service: PromotionService = Depends(get_service),
    db: AsyncSession = Depends(get_db),
) -> List[PromotionApplicationRead]:
    from sqlalchemy import select as sa_select
    # Verify promotion belongs to tenant
    promo = await service.get_promotion(promotion_id, tenant_id)
    if not promo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found")

    from .models import PromotionApplication as PA
    q = sa_select(PA).where(PA.promotion_id == promotion_id).order_by(PA.applied_at.desc()).limit(500)
    result = await db.execute(q)
    apps = result.scalars().all()
    return [PromotionApplicationRead.model_validate(a) for a in apps]
