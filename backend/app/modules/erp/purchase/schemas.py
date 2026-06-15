from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime, date
from decimal import Decimal
from app.modules.erp.purchase.models import SupplierStatus, POStatus, ReceiptStatus


# Supplier
class SupplierCreate(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    bank_account: Optional[str] = None
    payment_terms: Optional[str] = None
    currency: str = "USD"
    status: SupplierStatus = SupplierStatus.active
    notes: Optional[str] = None
    rating: Optional[Decimal] = None


class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    bank_account: Optional[str] = None
    payment_terms: Optional[str] = None
    currency: Optional[str] = None
    status: Optional[SupplierStatus] = None
    notes: Optional[str] = None
    rating: Optional[Decimal] = None


class SupplierResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    payment_terms: Optional[str] = None
    currency: str
    status: SupplierStatus
    notes: Optional[str] = None
    rating: Optional[Decimal] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SupplierPerformance(BaseModel):
    supplier_id: int
    supplier_name: str
    total_orders: int
    total_value: Decimal
    on_time_delivery_rate: float


# Purchase Order Line
class POLineCreate(BaseModel):
    product_id: Optional[int] = None
    product_name: str
    description: Optional[str] = None
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal = Decimal("0")
    uom: str = "unit"


class POLineResponse(BaseModel):
    id: int
    order_id: int
    product_id: Optional[int] = None
    product_name: str
    description: Optional[str] = None
    quantity: Decimal
    quantity_received: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    subtotal: Decimal
    uom: str

    model_config = {"from_attributes": True}


# Purchase Order
class PurchaseOrderCreate(BaseModel):
    supplier_id: int
    order_date: Optional[date] = None
    expected_date: Optional[date] = None
    currency: str = "USD"
    notes: Optional[str] = None
    payment_terms: Optional[str] = None
    warehouse_id: Optional[int] = None
    lines: List[POLineCreate]


class PurchaseOrderUpdate(BaseModel):
    order_date: Optional[date] = None
    expected_date: Optional[date] = None
    currency: Optional[str] = None
    notes: Optional[str] = None
    payment_terms: Optional[str] = None
    lines: Optional[List[POLineCreate]] = None


class PurchaseOrderResponse(BaseModel):
    id: int
    tenant_id: int
    number: Optional[str] = None
    supplier_id: int
    status: POStatus
    order_date: Optional[date] = None
    expected_date: Optional[date] = None
    currency: str
    amount_untaxed: Decimal
    amount_tax: Decimal
    amount_total: Decimal
    notes: Optional[str] = None
    payment_terms: Optional[str] = None
    assigned_to: Optional[int] = None
    confirmed_at: Optional[datetime] = None
    lines: List[POLineResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Goods Receipt Line
class ReceiptLineCreate(BaseModel):
    order_line_id: Optional[int] = None
    product_id: Optional[int] = None
    product_name: str
    quantity_expected: Decimal
    quantity_received: Decimal
    lot_number: Optional[str] = None
    location_id: Optional[int] = None


class ReceiptLineResponse(BaseModel):
    id: int
    receipt_id: int
    order_line_id: Optional[int] = None
    product_id: Optional[int] = None
    product_name: str
    quantity_expected: Decimal
    quantity_received: Decimal
    lot_number: Optional[str] = None
    location_id: Optional[int] = None

    model_config = {"from_attributes": True}


# Goods Receipt
class GoodsReceiptCreate(BaseModel):
    warehouse_id: Optional[int] = None
    notes: Optional[str] = None
    lines: List[ReceiptLineCreate]


class GoodsReceiptResponse(BaseModel):
    id: int
    tenant_id: int
    order_id: int
    number: Optional[str] = None
    status: ReceiptStatus
    received_at: Optional[datetime] = None
    received_by: Optional[int] = None
    warehouse_id: Optional[int] = None
    notes: Optional[str] = None
    lines: List[ReceiptLineResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
