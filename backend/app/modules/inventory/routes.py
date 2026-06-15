from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.inventory.schemas import (
    ProductCategoryCreate, ProductCategoryUpdate, ProductCategoryResponse,
    ProductCreate, ProductUpdate, ProductResponse,
    WarehouseCreate, WarehouseUpdate, WarehouseResponse,
    LocationCreate, LocationUpdate, LocationResponse,
    StockMoveCreate, StockMoveResponse,
    LotCreate, LotResponse,
    StockOverviewItem, ProductStockByLocation,
    InventoryAdjustment, AdjustmentResponse,
)
from app.modules.inventory.service import inventory_service

router = APIRouter(prefix="/inventory", tags=["Inventory"])


# --- Product Categories ---
@router.get("/categories", response_model=List[ProductCategoryResponse])
async def list_categories(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.get_categories(db, current_user.tenant_id)


@router.post("/categories", response_model=ProductCategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(data: ProductCategoryCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.create_category(db, current_user.tenant_id, data)


@router.get("/categories/{cat_id}", response_model=ProductCategoryResponse)
async def get_category(cat_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.get_category(db, current_user.tenant_id, cat_id)


@router.put("/categories/{cat_id}", response_model=ProductCategoryResponse)
async def update_category(cat_id: int, data: ProductCategoryUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.update_category(db, current_user.tenant_id, cat_id, data)


@router.delete("/categories/{cat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(cat_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await inventory_service.delete_category(db, current_user.tenant_id, cat_id)


# --- Products ---
@router.get("/products", response_model=List[ProductResponse])
async def list_products(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    products = await inventory_service.get_products(db, current_user.tenant_id, skip, limit)
    return [ProductResponse.model_validate(p) for p in products]


@router.post("/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(data: ProductCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    product = await inventory_service.create_product(db, current_user.tenant_id, data)
    return ProductResponse.model_validate(product)


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    product = await inventory_service.get_product(db, current_user.tenant_id, product_id)
    return ProductResponse.model_validate(product)


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(product_id: int, data: ProductUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    product = await inventory_service.update_product(db, current_user.tenant_id, product_id, data)
    return ProductResponse.model_validate(product)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(product_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await inventory_service.delete_product(db, current_user.tenant_id, product_id)


@router.get("/products/{product_id}/stock", response_model=List[ProductStockByLocation])
async def product_stock(
    product_id: int,
    warehouse_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    return await inventory_service.get_product_stock(db, current_user.tenant_id, product_id, warehouse_id)


# --- Warehouses ---
@router.get("/warehouses", response_model=List[WarehouseResponse])
async def list_warehouses(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.get_warehouses(db, current_user.tenant_id)


@router.post("/warehouses", response_model=WarehouseResponse, status_code=status.HTTP_201_CREATED)
async def create_warehouse(data: WarehouseCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.create_warehouse(db, current_user.tenant_id, data)


@router.get("/warehouses/{warehouse_id}", response_model=WarehouseResponse)
async def get_warehouse(warehouse_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.get_warehouse(db, current_user.tenant_id, warehouse_id)


@router.put("/warehouses/{warehouse_id}", response_model=WarehouseResponse)
async def update_warehouse(warehouse_id: int, data: WarehouseUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.update_warehouse(db, current_user.tenant_id, warehouse_id, data)


@router.delete("/warehouses/{warehouse_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_warehouse(warehouse_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await inventory_service.delete_warehouse(db, current_user.tenant_id, warehouse_id)


# --- Locations ---
@router.get("/locations", response_model=List[LocationResponse])
async def list_locations(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.get_locations(db, current_user.tenant_id)


@router.post("/locations", response_model=LocationResponse, status_code=status.HTTP_201_CREATED)
async def create_location(data: LocationCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.create_location(db, current_user.tenant_id, data)


@router.get("/locations/{location_id}", response_model=LocationResponse)
async def get_location(location_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.get_location(db, current_user.tenant_id, location_id)


@router.put("/locations/{location_id}", response_model=LocationResponse)
async def update_location(location_id: int, data: LocationUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await inventory_service.update_location(db, current_user.tenant_id, location_id, data)


@router.delete("/locations/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_location(location_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await inventory_service.delete_location(db, current_user.tenant_id, location_id)


# --- Stock Moves ---
@router.get("/stock-moves", response_model=List[StockMoveResponse])
async def list_stock_moves(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    moves = await inventory_service.get_stock_moves(db, current_user.tenant_id, skip, limit)
    return [StockMoveResponse.model_validate(m) for m in moves]


@router.post("/stock-moves", response_model=StockMoveResponse, status_code=status.HTTP_201_CREATED)
async def create_stock_move(data: StockMoveCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    move = await inventory_service.create_stock_move(db, current_user.tenant_id, data)
    return StockMoveResponse.model_validate(move)


@router.post("/stock-moves/{move_id}/confirm", response_model=StockMoveResponse)
async def confirm_stock_move(move_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    move = await inventory_service.do_stock_move(db, current_user.tenant_id, move_id)
    return StockMoveResponse.model_validate(move)


# --- Stock Overview ---
@router.get("/stock-overview", response_model=List[StockOverviewItem])
async def stock_overview(
    warehouse_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    return await inventory_service.get_stock_overview(db, current_user.tenant_id, warehouse_id)


# --- Inventory Adjustment ---
@router.post("/adjust", response_model=StockMoveResponse)
async def adjust_inventory(
    data: InventoryAdjustment,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    move = await inventory_service.adjust_inventory(
        db, current_user.tenant_id, data.product_id, data.location_id, data.qty, data.reason
    )
    return StockMoveResponse.model_validate(move)
