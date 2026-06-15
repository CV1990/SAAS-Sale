from typing import Optional, List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.inventory.schemas import (
    ProductCategoryCreate, ProductCategoryUpdate, ProductCategoryResponse,
    ProductCreate, ProductUpdate, ProductResponse,
    WarehouseCreate, WarehouseUpdate, WarehouseResponse,
    LocationCreate, LocationUpdate, LocationResponse,
    StockMoveCreate, StockMoveResponse,
    StockOverviewResponse, StockQuantResponse,
    InventoryAdjustment,
)
from app.modules.inventory.service import inventory_service
from app.modules.crm.schemas import PaginatedResponse

router = APIRouter(prefix="/inventory", tags=["inventory"])


# ── Product Categories ─────────────────────────────────────────────────────────

@router.get("/categories", response_model=PaginatedResponse[ProductCategoryResponse])
async def list_categories(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await inventory_service.get_categories(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/categories", response_model=ProductCategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    data: ProductCategoryCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.create_category(db, current_user.tenant_id, data)


@router.get("/categories/{cat_id}", response_model=ProductCategoryResponse)
async def get_category(
    cat_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.get_category(db, cat_id, current_user.tenant_id)


@router.put("/categories/{cat_id}", response_model=ProductCategoryResponse)
async def update_category(
    cat_id: int,
    data: ProductCategoryUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.update_category(db, cat_id, current_user.tenant_id, data)


@router.delete("/categories/{cat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    cat_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await inventory_service.delete_category(db, cat_id, current_user.tenant_id)


# ── Products ──────────────────────────────────────────────────────────────────

@router.get("/products", response_model=PaginatedResponse[ProductResponse])
async def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await inventory_service.get_products(db, current_user.tenant_id, skip, limit, search)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.create_product(db, current_user.tenant_id, data)


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.get_product(db, product_id, current_user.tenant_id)


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.update_product(db, product_id, current_user.tenant_id, data)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await inventory_service.delete_product(db, product_id, current_user.tenant_id)


@router.get("/products/{product_id}/stock", response_model=List[StockQuantResponse])
async def get_product_stock(
    product_id: int,
    warehouse_id: Optional[int] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.get_product_stock(db, product_id, current_user.tenant_id, warehouse_id)


# ── Warehouses ────────────────────────────────────────────────────────────────

@router.get("/warehouses", response_model=PaginatedResponse[WarehouseResponse])
async def list_warehouses(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await inventory_service.get_warehouses(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/warehouses", response_model=WarehouseResponse, status_code=status.HTTP_201_CREATED)
async def create_warehouse(
    data: WarehouseCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.create_warehouse(db, current_user.tenant_id, data)


@router.get("/warehouses/{wh_id}", response_model=WarehouseResponse)
async def get_warehouse(
    wh_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.get_warehouse(db, wh_id, current_user.tenant_id)


@router.put("/warehouses/{wh_id}", response_model=WarehouseResponse)
async def update_warehouse(
    wh_id: int,
    data: WarehouseUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.update_warehouse(db, wh_id, current_user.tenant_id, data)


@router.delete("/warehouses/{wh_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_warehouse(
    wh_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await inventory_service.delete_warehouse(db, wh_id, current_user.tenant_id)


# ── Locations ─────────────────────────────────────────────────────────────────

@router.get("/locations", response_model=PaginatedResponse[LocationResponse])
async def list_locations(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await inventory_service.get_locations(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/locations", response_model=LocationResponse, status_code=status.HTTP_201_CREATED)
async def create_location(
    data: LocationCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.create_location(db, current_user.tenant_id, data)


@router.get("/locations/{loc_id}", response_model=LocationResponse)
async def get_location(
    loc_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.get_location(db, loc_id, current_user.tenant_id)


@router.put("/locations/{loc_id}", response_model=LocationResponse)
async def update_location(
    loc_id: int,
    data: LocationUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.update_location(db, loc_id, current_user.tenant_id, data)


@router.delete("/locations/{loc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_location(
    loc_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await inventory_service.delete_location(db, loc_id, current_user.tenant_id)


# ── Stock Moves ───────────────────────────────────────────────────────────────

@router.get("/stock-moves", response_model=PaginatedResponse[StockMoveResponse])
async def list_stock_moves(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await inventory_service.get_stock_moves(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/stock-moves", response_model=StockMoveResponse, status_code=status.HTTP_201_CREATED)
async def create_stock_move(
    data: StockMoveCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.create_stock_move(db, current_user.tenant_id, data)


@router.post("/stock-moves/{move_id}/confirm", response_model=StockMoveResponse)
async def confirm_stock_move(
    move_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.do_stock_move(db, move_id, current_user.tenant_id)


# ── Stock Overview & Adjustments ──────────────────────────────────────────────

@router.get("/stock-overview", response_model=StockOverviewResponse)
async def stock_overview(
    warehouse_id: Optional[int] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.get_stock_overview(db, current_user.tenant_id, warehouse_id)


@router.post("/adjust", response_model=StockMoveResponse)
async def adjust_inventory(
    data: InventoryAdjustment,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await inventory_service.adjust_inventory(db, current_user.tenant_id, data)
