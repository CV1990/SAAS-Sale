from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.sales.schemas import (
    CustomerCreate, CustomerUpdate, CustomerResponse,
    PriceListCreate, PriceListUpdate, PriceListResponse,
    SalesOrderCreate, SalesOrderUpdate, SalesOrderResponse,
    ShipOrderRequest, ShipmentResponse,
    DashboardStats, RegionalSales, PriceCalculation,
)
from app.modules.sales.service import sales_service
from app.modules.sales.models import CustomerSegment, OrderState

router = APIRouter(prefix="/sales", tags=["Sales"])


# --- Customers ---
@router.get("/customers", response_model=List[CustomerResponse])
async def list_customers(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    segment: Optional[CustomerSegment] = Query(None),
    region: Optional[str] = Query(None),
    assigned_to: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    customers, total = await sales_service.get_customers(
        db, current_user.tenant_id, segment, region, assigned_to, search, skip, limit
    )
    return [CustomerResponse.model_validate(c) for c in customers]


@router.post("/customers", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
async def create_customer(data: CustomerCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    customer = await sales_service.create_customer(db, current_user.tenant_id, data)
    return CustomerResponse.model_validate(customer)


@router.get("/customers/{customer_id}", response_model=CustomerResponse)
async def get_customer(customer_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    customer = await sales_service.get_customer(db, current_user.tenant_id, customer_id)
    return CustomerResponse.model_validate(customer)


@router.put("/customers/{customer_id}", response_model=CustomerResponse)
async def update_customer(customer_id: int, data: CustomerUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    customer = await sales_service.update_customer(db, current_user.tenant_id, customer_id, data)
    return CustomerResponse.model_validate(customer)


@router.delete("/customers/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_customer(customer_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await sales_service.delete_customer(db, current_user.tenant_id, customer_id)


# --- Price Lists ---
@router.get("/price-lists", response_model=List[PriceListResponse])
async def list_price_lists(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    pls = await sales_service.get_price_lists(db, current_user.tenant_id)
    return [PriceListResponse.model_validate(p) for p in pls]


@router.post("/price-lists", response_model=PriceListResponse, status_code=status.HTTP_201_CREATED)
async def create_price_list(data: PriceListCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    pl = await sales_service.create_price_list(db, current_user.tenant_id, data)
    return PriceListResponse.model_validate(pl)


@router.get("/price-lists/{pl_id}", response_model=PriceListResponse)
async def get_price_list(pl_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    pl = await sales_service.get_price_list(db, current_user.tenant_id, pl_id)
    return PriceListResponse.model_validate(pl)


@router.put("/price-lists/{pl_id}", response_model=PriceListResponse)
async def update_price_list(pl_id: int, data: PriceListUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    pl = await sales_service.update_price_list(db, current_user.tenant_id, pl_id, data)
    return PriceListResponse.model_validate(pl)


@router.delete("/price-lists/{pl_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_price_list(pl_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await sales_service.delete_price_list(db, current_user.tenant_id, pl_id)


# --- Sales Orders ---
@router.get("/orders", response_model=List[SalesOrderResponse])
async def list_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    state: Optional[OrderState] = Query(None),
    region: Optional[str] = Query(None),
    customer_id: Optional[int] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    orders, total = await sales_service.get_orders(
        db, current_user.tenant_id, state, region, customer_id, date_from, date_to, skip, limit
    )
    return [SalesOrderResponse.model_validate(o) for o in orders]


@router.post("/orders", response_model=SalesOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(data: SalesOrderCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    order = await sales_service.create_order(db, current_user.tenant_id, data)
    return SalesOrderResponse.model_validate(order)


@router.get("/orders/{order_id}", response_model=SalesOrderResponse)
async def get_order(order_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    order = await sales_service.get_order(db, current_user.tenant_id, order_id)
    return SalesOrderResponse.model_validate(order)


@router.put("/orders/{order_id}", response_model=SalesOrderResponse)
async def update_order(order_id: int, data: SalesOrderUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    order = await sales_service.update_order(db, current_user.tenant_id, order_id, data)
    return SalesOrderResponse.model_validate(order)


@router.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_order(order_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await sales_service.delete_order(db, current_user.tenant_id, order_id)


@router.post("/orders/{order_id}/confirm", response_model=SalesOrderResponse)
async def confirm_order(order_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    order = await sales_service.confirm_order(db, current_user.tenant_id, order_id)
    return SalesOrderResponse.model_validate(order)


@router.post("/orders/{order_id}/ship", response_model=ShipmentResponse)
async def ship_order(order_id: int, data: ShipOrderRequest, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    shipment = await sales_service.ship_order(db, current_user.tenant_id, order_id, data)
    return ShipmentResponse.model_validate(shipment)


# --- Shipments ---
@router.get("/shipments", response_model=List[ShipmentResponse])
async def list_shipments(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    shipments = await sales_service.get_shipments(db, current_user.tenant_id, skip, limit)
    return [ShipmentResponse.model_validate(s) for s in shipments]


@router.get("/shipments/{shipment_id}", response_model=ShipmentResponse)
async def get_shipment(shipment_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    shipment = await sales_service.get_shipment(db, current_user.tenant_id, shipment_id)
    return ShipmentResponse.model_validate(shipment)


# --- Dashboard ---
@router.get("/dashboard-stats", response_model=DashboardStats)
async def dashboard_stats(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await sales_service.get_dashboard_stats(db, current_user.tenant_id)


@router.get("/orders-by-region", response_model=List[RegionalSales])
async def orders_by_region(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await sales_service.get_orders_by_region(db, current_user.tenant_id)
