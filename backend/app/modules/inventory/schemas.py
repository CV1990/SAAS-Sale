from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime
from decimal import Decimal
from app.modules.inventory.models import ProductType, StockMoveState, StockMoveType


# Product Category schemas
class ProductCategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: Optional[str] = None
    parent_id: Optional[int] = None
    description: Optional[str] = None


class ProductCategoryUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    parent_id: Optional[int] = None
    description: Optional[str] = None


class ProductCategoryResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    code: Optional[str] = None
    parent_id: Optional[int] = None
    description: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Product schemas
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: Optional[str] = None
    barcode: Optional[str] = None
    description: Optional[str] = None
    type: ProductType = ProductType.product
    category_id: Optional[int] = None
    uom: str = "unit"
    purchase_uom: Optional[str] = None
    sale_price: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None
    currency: str = "USD"
    weight: Optional[Decimal] = None
    volume: Optional[Decimal] = None
    reorder_point: Optional[Decimal] = None
    reorder_qty: Optional[Decimal] = None
    tags: Optional[List[str]] = []
    image_url: Optional[str] = None
    is_tracked: bool = True
    is_sellable: bool = True
    is_purchasable: bool = True
    tax_id: Optional[int] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    barcode: Optional[str] = None
    description: Optional[str] = None
    type: Optional[ProductType] = None
    category_id: Optional[int] = None
    uom: Optional[str] = None
    purchase_uom: Optional[str] = None
    sale_price: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None
    currency: Optional[str] = None
    weight: Optional[Decimal] = None
    volume: Optional[Decimal] = None
    reorder_point: Optional[Decimal] = None
    reorder_qty: Optional[Decimal] = None
    tags: Optional[List[str]] = None
    image_url: Optional[str] = None
    is_tracked: Optional[bool] = None
    is_sellable: Optional[bool] = None
    is_purchasable: Optional[bool] = None
    tax_id: Optional[int] = None


class ProductResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    code: Optional[str] = None
    barcode: Optional[str] = None
    description: Optional[str] = None
    type: ProductType
    category_id: Optional[int] = None
    uom: str
    purchase_uom: Optional[str] = None
    sale_price: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None
    currency: str
    weight: Optional[Decimal] = None
    volume: Optional[Decimal] = None
    reorder_point: Optional[Decimal] = None
    reorder_qty: Optional[Decimal] = None
    tags: Optional[List[Any]] = []
    image_url: Optional[str] = None
    is_tracked: bool
    is_sellable: bool
    is_purchasable: bool
    tax_id: Optional[int] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Warehouse schemas
class WarehouseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    manager_id: Optional[int] = None
    phone: Optional[str] = None


class WarehouseUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    manager_id: Optional[int] = None
    phone: Optional[str] = None


class WarehouseResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    code: str
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    manager_id: Optional[int] = None
    phone: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Location schemas
class LocationCreate(BaseModel):
    warehouse_id: Optional[int] = None
    name: str = Field(..., min_length=1, max_length=255)
    parent_id: Optional[int] = None
    barcode: Optional[str] = None
    is_virtual: bool = False
    usage: str = "internal"


class LocationUpdate(BaseModel):
    warehouse_id: Optional[int] = None
    name: Optional[str] = None
    parent_id: Optional[int] = None
    barcode: Optional[str] = None
    is_virtual: Optional[bool] = None
    usage: Optional[str] = None


class LocationResponse(BaseModel):
    id: int
    tenant_id: int
    warehouse_id: Optional[int] = None
    name: str
    complete_name: Optional[str] = None
    parent_id: Optional[int] = None
    barcode: Optional[str] = None
    is_virtual: bool
    usage: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Stock Move schemas
class StockMoveCreate(BaseModel):
    name: Optional[str] = None
    product_id: int
    lot_id: Optional[int] = None
    source_location_id: Optional[int] = None
    dest_location_id: Optional[int] = None
    quantity: Decimal = Field(..., gt=0)
    uom: str = "unit"
    move_type: StockMoveType = StockMoveType.internal
    reference: Optional[str] = None
    scheduled_date: Optional[datetime] = None
    origin: Optional[str] = None
    notes: Optional[str] = None
    unit_cost: Optional[Decimal] = None


class StockMoveResponse(BaseModel):
    id: int
    tenant_id: int
    name: Optional[str] = None
    product_id: int
    lot_id: Optional[int] = None
    source_location_id: Optional[int] = None
    dest_location_id: Optional[int] = None
    quantity: Decimal
    uom: str
    state: StockMoveState
    move_type: StockMoveType
    reference: Optional[str] = None
    scheduled_date: Optional[datetime] = None
    done_at: Optional[datetime] = None
    origin: Optional[str] = None
    notes: Optional[str] = None
    unit_cost: Optional[Decimal] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Stock Quant schemas
class StockQuantResponse(BaseModel):
    id: int
    tenant_id: int
    product_id: int
    location_id: int
    lot_id: Optional[int] = None
    quantity: Decimal
    reserved_qty: Decimal
    unit_cost: Optional[Decimal] = None

    model_config = {"from_attributes": True}


# Lot schemas
class LotCreate(BaseModel):
    product_id: int
    name: str = Field(..., min_length=1, max_length=100)
    expiration_date: Optional[datetime] = None
    notes: Optional[str] = None


class LotResponse(BaseModel):
    id: int
    tenant_id: int
    product_id: int
    name: str
    expiration_date: Optional[datetime] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class StockOverviewItem(BaseModel):
    product_id: int
    product_name: str
    product_code: Optional[str] = None
    uom: str
    total_qty: Decimal
    reserved_qty: Decimal
    available_qty: Decimal
    reorder_point: Optional[Decimal] = None
    needs_reorder: bool


class ProductStockByLocation(BaseModel):
    location_id: int
    location_name: str
    quantity: Decimal
    reserved_qty: Decimal
    lot_id: Optional[int] = None


class InventoryAdjustment(BaseModel):
    product_id: int
    location_id: int
    qty: Decimal
    reason: Optional[str] = None


class AdjustmentResponse(BaseModel):
    move_id: int
    product_id: int
    location_id: int
    qty: Decimal
    reason: Optional[str] = None
