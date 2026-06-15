from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Any
from datetime import datetime, date
from decimal import Decimal
from app.modules.erp.purchase.models import SupplierStatus, PurchaseOrderStatus, GoodsReceiptStatus


# Supplier schemas
class SupplierCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    website: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    payment_terms: int = 30
    currency: str = "USD"
    status: SupplierStatus = SupplierStatus.active
    notes: Optional[str] = None
    contact_person: Optional[str] = None
    bank_info: Optional[dict] = {}
    rating: Optional[Decimal] = None


class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    website: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    payment_terms: Optional[int] = None
    currency: Optional[str] = None
    status: Optional[SupplierStatus] = None
    notes: Optional[str] = None
    contact_person: Optional[str] = None
    bank_info: Optional[dict] = None
    rating: Optional[Decimal] = None


class SupplierResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    code: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    website: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    payment_terms: int
    currency: str
    status: SupplierStatus
    notes: Optional[str] = None
    contact_person: Optional[str] = None
    bank_info: Optional[Any] = {}
    rating: Optional[Decimal] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Purchase Order Line schemas
class PurchaseOrderLineCreate(BaseModel):
    product_id: Optional[int] = None
    description: str
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    discount: Decimal = Decimal("0")
    tax_rate: Decimal = Decimal("0")
    uom: Optional[str] = None


class PurchaseOrderLineResponse(BaseModel):
    id: int
    order_id: int
    product_id: Optional[int] = None
    description: str
    quantity: Decimal
    unit_price: Decimal
    discount: Decimal
    tax_rate: Decimal
    subtotal: Decimal
    received_qty: Decimal
    uom: Optional[str] = None

    model_config = {"from_attributes": True}


# Purchase Order schemas
class PurchaseOrderCreate(BaseModel):
    supplier_id: int
    order_date: Optional[date] = None
    expected_date: Optional[date] = None
    currency: str = "USD"
    notes: Optional[str] = None
    shipping_address: Optional[str] = None
    payment_terms: Optional[int] = None
    tags: Optional[List[str]] = []
    lines: List[PurchaseOrderLineCreate] = []


class PurchaseOrderUpdate(BaseModel):
    supplier_id: Optional[int] = None
    order_date: Optional[date] = None
    expected_date: Optional[date] = None
    currency: Optional[str] = None
    notes: Optional[str] = None
    shipping_address: Optional[str] = None
    payment_terms: Optional[int] = None
    tags: Optional[List[str]] = None


class PurchaseOrderResponse(BaseModel):
    id: int
    tenant_id: int
    number: Optional[str] = None
    supplier_id: int
    status: PurchaseOrderStatus
    order_date: Optional[date] = None
    expected_date: Optional[date] = None
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal
    notes: Optional[str] = None
    shipping_address: Optional[str] = None
    payment_terms: Optional[int] = None
    created_by: Optional[int] = None
    confirmed_by: Optional[int] = None
    confirmed_at: Optional[datetime] = None
    tags: Optional[List[Any]] = []
    lines: List[PurchaseOrderLineResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Goods Receipt Line schemas
class GoodsReceiptLineCreate(BaseModel):
    purchase_order_line_id: Optional[int] = None
    product_id: Optional[int] = None
    description: Optional[str] = None
    quantity_ordered: Decimal = Decimal("0")
    quantity_received: Decimal = Field(..., gt=0)
    uom: Optional[str] = None
    location_id: Optional[int] = None
    lot_number: Optional[str] = None


class GoodsReceiptLineResponse(BaseModel):
    id: int
    receipt_id: int
    purchase_order_line_id: Optional[int] = None
    product_id: Optional[int] = None
    description: Optional[str] = None
    quantity_ordered: Decimal
    quantity_received: Decimal
    uom: Optional[str] = None
    location_id: Optional[int] = None
    lot_number: Optional[str] = None

    model_config = {"from_attributes": True}


# Goods Receipt schemas
class GoodsReceiptCreate(BaseModel):
    purchase_order_id: int
    receipt_date: Optional[date] = None
    warehouse_id: Optional[int] = None
    notes: Optional[str] = None
    lines: List[GoodsReceiptLineCreate] = []


class GoodsReceiptResponse(BaseModel):
    id: int
    tenant_id: int
    purchase_order_id: int
    number: Optional[str] = None
    status: GoodsReceiptStatus
    receipt_date: Optional[date] = None
    warehouse_id: Optional[int] = None
    notes: Optional[str] = None
    received_by: Optional[int] = None
    lines: List[GoodsReceiptLineResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SupplierPerformance(BaseModel):
    supplier_id: int
    supplier_name: str
    total_orders: int
    confirmed_orders: int
    received_orders: int
    on_time_rate: float
    total_value: Decimal
