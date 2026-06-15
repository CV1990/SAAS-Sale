from typing import Optional, List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.sales.models import CustomerSegment, OrderState
from app.modules.sales.schemas import (
    CustomerCreate, CustomerUpdate, CustomerResponse, CustomerFilter,
    PriceListCreate, PriceListUpdate, PriceListResponse,
    SalesOrderCreate, SalesOrderUpdate, SalesOrderResponse, SalesOrderFilter,
    ShipOrderRequest, ShipmentResponse,
    DashboardStats, RegionSales, PriceCalculation,
)
from app.modules.sales.service import sales_service
from app.modules.crm.schemas import PaginatedResponse

router = APIRouter(prefix="/sales", tags=["sales"])


# ── Customers ─────────────────────────────────────────────────────────────────

@router.get("/customers", response_model=PaginatedResponse[CustomerResponse])
async def list_customers(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = Query(None),
    segment: Optional[CustomerSegment] = Query(None),
    region: Optional[str] = Query(None),
    assigned_to: Optional[int] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    filters = CustomerFilter(segment=segment, region=region, assigned_to=assigned_to, search=search)
    total, items = await sales_service.get_customers(db, current_user.tenant_id, filters, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/customers", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
async def create_customer(
    data: CustomerCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.create_customer(db, current_user.tenant_id, data)


@router.get("/customers/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.get_customer(db, customer_id, current_user.tenant_id)


@router.put("/customers/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: int,
    data: CustomerUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.update_customer(db, customer_id, current_user.tenant_id, data)


@router.delete("/customers/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_customer(
    customer_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await sales_service.delete_customer(db, customer_id, current_user.tenant_id)


# ── Price Lists ───────────────────────────────────────────────────────────────

@router.get("/price-lists", response_model=PaginatedResponse[PriceListResponse])
async def list_price_lists(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await sales_service.get_price_lists(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/price-lists", response_model=PriceListResponse, status_code=status.HTTP_201_CREATED)
async def create_price_list(
    data: PriceListCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.create_price_list(db, current_user.tenant_id, data)


@router.get("/price-lists/{pl_id}", response_model=PriceListResponse)
async def get_price_list(
    pl_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.get_price_list(db, pl_id, current_user.tenant_id)


@router.put("/price-lists/{pl_id}", response_model=PriceListResponse)
async def update_price_list(
    pl_id: int,
    data: PriceListUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.update_price_list(db, pl_id, current_user.tenant_id, data)


@router.delete("/price-lists/{pl_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_price_list(
    pl_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await sales_service.delete_price_list(db, pl_id, current_user.tenant_id)


# ── Sales Orders ──────────────────────────────────────────────────────────────

@router.get("/orders", response_model=PaginatedResponse[SalesOrderResponse])
async def list_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    state: Optional[OrderState] = Query(None),
    region: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    customer_id: Optional[int] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    from datetime import datetime
    filters = SalesOrderFilter(
        state=state,
        region=region,
        customer_id=customer_id,
        date_from=datetime.fromisoformat(date_from) if date_from else None,
        date_to=datetime.fromisoformat(date_to) if date_to else None,
    )
    total, items = await sales_service.get_orders(db, current_user.tenant_id, filters, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/orders", response_model=SalesOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    data: SalesOrderCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.create_order(db, current_user.tenant_id, data)


@router.get("/orders/{order_id}", response_model=SalesOrderResponse)
async def get_order(
    order_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.get_order(db, order_id, current_user.tenant_id)


@router.put("/orders/{order_id}", response_model=SalesOrderResponse)
async def update_order(
    order_id: int,
    data: SalesOrderUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.update_order(db, order_id, current_user.tenant_id, data)


@router.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_order(
    order_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await sales_service.delete_order(db, order_id, current_user.tenant_id)


@router.post("/orders/{order_id}/confirm", response_model=SalesOrderResponse)
async def confirm_order(
    order_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.confirm_order(db, order_id, current_user.tenant_id)


@router.post("/orders/{order_id}/ship", response_model=ShipmentResponse)
async def ship_order(
    order_id: int,
    data: ShipOrderRequest,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.ship_order(db, order_id, current_user.tenant_id, data)


# ── Shipments ─────────────────────────────────────────────────────────────────

@router.get("/shipments", response_model=PaginatedResponse[ShipmentResponse])
async def list_shipments(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    order_id: Optional[int] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await sales_service.get_shipments(db, current_user.tenant_id, order_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.get("/shipments/{shipment_id}", response_model=ShipmentResponse)
async def get_shipment(
    shipment_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.get_shipment(db, shipment_id, current_user.tenant_id)


# ── Dashboard & Reports ───────────────────────────────────────────────────────

@router.get("/dashboard-stats", response_model=DashboardStats)
async def dashboard_stats(
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.get_dashboard_stats(db, current_user.tenant_id)


@router.get("/orders-by-region", response_model=List[RegionSales])
async def orders_by_region(
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.get_orders_by_region(db, current_user.tenant_id)


@router.get("/price-calculation", response_model=PriceCalculation)
async def price_calculation(
    customer_id: int = Query(...),
    product_id: int = Query(...),
    quantity: Decimal = Query(Decimal("1")),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await sales_service.apply_price_list(db, customer_id, product_id, quantity, current_user.tenant_id)
