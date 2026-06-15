from typing import List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.erp.purchase.schemas import (
    SupplierCreate, SupplierUpdate, SupplierResponse,
    PurchaseOrderCreate, PurchaseOrderUpdate, PurchaseOrderResponse,
    GoodsReceiptCreate, GoodsReceiptResponse,
    SupplierPerformance,
)
from app.modules.erp.purchase.service import purchase_service

router = APIRouter(prefix="/purchase", tags=["Purchase"])


# --- Suppliers ---
@router.get("/suppliers", response_model=List[SupplierResponse])
async def list_suppliers(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    return await purchase_service.get_suppliers(db, current_user.tenant_id, skip, limit)


@router.post("/suppliers", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
async def create_supplier(data: SupplierCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await purchase_service.create_supplier(db, current_user.tenant_id, data)


@router.get("/suppliers/{supplier_id}", response_model=SupplierResponse)
async def get_supplier(supplier_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await purchase_service.get_supplier(db, current_user.tenant_id, supplier_id)


@router.put("/suppliers/{supplier_id}", response_model=SupplierResponse)
async def update_supplier(supplier_id: int, data: SupplierUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await purchase_service.update_supplier(db, current_user.tenant_id, supplier_id, data)


@router.delete("/suppliers/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_supplier(supplier_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await purchase_service.delete_supplier(db, current_user.tenant_id, supplier_id)


@router.get("/suppliers/performance", response_model=List[SupplierPerformance])
async def supplier_performance(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await purchase_service.get_supplier_performance(db, current_user.tenant_id)


# --- Purchase Orders ---
@router.get("/orders", response_model=List[PurchaseOrderResponse])
async def list_purchase_orders(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    orders = await purchase_service.get_purchase_orders(db, current_user.tenant_id, skip, limit)
    return [PurchaseOrderResponse.model_validate(o) for o in orders]


@router.post("/orders", response_model=PurchaseOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_purchase_order(data: PurchaseOrderCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    order = await purchase_service.create_purchase_order(db, current_user.tenant_id, data, current_user.id)
    return PurchaseOrderResponse.model_validate(order)


@router.get("/orders/{order_id}", response_model=PurchaseOrderResponse)
async def get_purchase_order(order_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    order = await purchase_service.get_purchase_order(db, current_user.tenant_id, order_id)
    return PurchaseOrderResponse.model_validate(order)


@router.put("/orders/{order_id}", response_model=PurchaseOrderResponse)
async def update_purchase_order(order_id: int, data: PurchaseOrderUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    order = await purchase_service.update_purchase_order(db, current_user.tenant_id, order_id, data)
    return PurchaseOrderResponse.model_validate(order)


@router.post("/orders/{order_id}/confirm", response_model=PurchaseOrderResponse)
async def confirm_order(order_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    order = await purchase_service.confirm_order(db, current_user.tenant_id, order_id, current_user.id)
    return PurchaseOrderResponse.model_validate(order)


@router.post("/orders/{order_id}/receive", response_model=GoodsReceiptResponse)
async def receive_goods(order_id: int, data: GoodsReceiptCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    receipt = await purchase_service.receive_goods(db, current_user.tenant_id, order_id, data, current_user.id)
    return GoodsReceiptResponse.model_validate(receipt)


# --- Goods Receipts ---
@router.get("/goods-receipts", response_model=List[GoodsReceiptResponse])
async def list_goods_receipts(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    receipts = await purchase_service.get_goods_receipts(db, current_user.tenant_id, skip, limit)
    return [GoodsReceiptResponse.model_validate(r) for r in receipts]
