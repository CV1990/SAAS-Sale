from typing import Optional, List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.erp.purchase.schemas import (
    SupplierCreate, SupplierUpdate, SupplierResponse, SupplierPerformance,
    PurchaseOrderCreate, PurchaseOrderUpdate, PurchaseOrderResponse,
    GoodsReceiptCreate, GoodsReceiptResponse,
)
from app.modules.erp.purchase.service import purchase_service
from app.modules.crm.schemas import PaginatedResponse

router = APIRouter(prefix="/purchase", tags=["purchase"])


# ── Suppliers ─────────────────────────────────────────────────────────────────

@router.get("/suppliers", response_model=PaginatedResponse[SupplierResponse])
async def list_suppliers(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await purchase_service.get_suppliers(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/suppliers", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
async def create_supplier(
    data: SupplierCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await purchase_service.create_supplier(db, current_user.tenant_id, data)


@router.get("/suppliers/{supplier_id}", response_model=SupplierResponse)
async def get_supplier(
    supplier_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await purchase_service.get_supplier(db, supplier_id, current_user.tenant_id)


@router.put("/suppliers/{supplier_id}", response_model=SupplierResponse)
async def update_supplier(
    supplier_id: int,
    data: SupplierUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await purchase_service.update_supplier(db, supplier_id, current_user.tenant_id, data)


@router.delete("/suppliers/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_supplier(
    supplier_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await purchase_service.delete_supplier(db, supplier_id, current_user.tenant_id)


@router.get("/suppliers/performance", response_model=List[SupplierPerformance])
async def supplier_performance(
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await purchase_service.get_supplier_performance(db, current_user.tenant_id)


# ── Purchase Orders ───────────────────────────────────────────────────────────

@router.get("/orders", response_model=PaginatedResponse[PurchaseOrderResponse])
async def list_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await purchase_service.get_purchase_orders(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/orders", response_model=PurchaseOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    data: PurchaseOrderCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await purchase_service.create_purchase_order(db, current_user.tenant_id, data)


@router.get("/orders/{order_id}", response_model=PurchaseOrderResponse)
async def get_order(
    order_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await purchase_service.get_purchase_order(db, order_id, current_user.tenant_id)


@router.put("/orders/{order_id}", response_model=PurchaseOrderResponse)
async def update_order(
    order_id: int,
    data: PurchaseOrderUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await purchase_service.update_purchase_order(db, order_id, current_user.tenant_id, data)


@router.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_order(
    order_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await purchase_service.delete_purchase_order(db, order_id, current_user.tenant_id)


@router.post("/orders/{order_id}/confirm", response_model=PurchaseOrderResponse)
async def confirm_order(
    order_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await purchase_service.confirm_order(db, order_id, current_user.tenant_id)


@router.post("/orders/{order_id}/receive", response_model=GoodsReceiptResponse)
async def receive_goods(
    order_id: int,
    data: GoodsReceiptCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await purchase_service.receive_goods(db, order_id, current_user.tenant_id, data, current_user.id)


# ── Goods Receipts ────────────────────────────────────────────────────────────

@router.get("/receipts", response_model=PaginatedResponse[GoodsReceiptResponse])
async def list_receipts(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    order_id: Optional[int] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await purchase_service.get_goods_receipts(db, current_user.tenant_id, order_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)
