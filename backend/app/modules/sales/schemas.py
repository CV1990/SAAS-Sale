from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any, Dict
from datetime import datetime, date
from decimal import Decimal
from app.modules.sales.models import CustomerType, CustomerSegment, OrderState, ShipmentState


# PriceList
class PriceListItemCreate(BaseModel):
    product_id: Optional[int] = None
    category_id: Optional[int] = None
    min_qty: Decimal = Decimal("1")
    price: Optional[Decimal] = None
    discount_percent: Decimal = Decimal("0")


class PriceListItemResponse(BaseModel):
    id: int
    price_list_id: int
    product_id: Optional[int] = None
    category_id: Optional[int] = None
    min_qty: Decimal
    price: Optional[Decimal] = None
    discount_percent: Decimal

    model_config = {"from_attributes": True}


class PriceListCreate(BaseModel):
    name: str
    currency: str = "USD"
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    is_default: bool = False
    items: Optional[List[PriceListItemCreate]] = []


class PriceListUpdate(BaseModel):
    name: Optional[str] = None
    currency: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    is_default: Optional[bool] = None


class PriceListResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    currency: str
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    is_default: bool
    is_active: bool
    created_at: datetime
    items: List[PriceListItemResponse] = []

    model_config = {"from_attributes": True}


# Customer
class CustomerCreate(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    type: CustomerType = CustomerType.B2B
    segment: CustomerSegment = CustomerSegment.REGULAR
    region: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    credit_limit: Decimal = Decimal("0")
    payment_terms: int = 30
    price_list_id: Optional[int] = None
    assigned_to: Optional[int] = None
    tags: Optional[List[str]] = []


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    type: Optional[CustomerType] = None
    segment: Optional[CustomerSegment] = None
    region: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    credit_limit: Optional[Decimal] = None
    payment_terms: Optional[int] = None
    price_list_id: Optional[int] = None
    assigned_to: Optional[int] = None
    tags: Optional[List[str]] = None


class CustomerResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    type: CustomerType
    segment: CustomerSegment
    region: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    credit_limit: Decimal
    payment_terms: int
    price_list_id: Optional[int] = None
    loyalty_points: int
    assigned_to: Optional[int] = None
    tags: Optional[List[Any]] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Sales Order Line
class SOLineCreate(BaseModel):
    product_id: int
    description: Optional[str] = None
    qty: Decimal
    unit_price: Decimal
    discount_percent: Decimal = Decimal("0")
    tax_rate: Decimal = Decimal("0")


class SOLineResponse(BaseModel):
    id: int
    order_id: int
    product_id: int
    description: Optional[str] = None
    qty: Decimal
    unit_price: Decimal
    discount_percent: Decimal
    discount_amount: Decimal
    tax_rate: Decimal
    subtotal: Decimal

    model_config = {"from_attributes": True}


# Sales Order
class SalesOrderCreate(BaseModel):
    customer_id: int
    date: Optional[datetime] = None
    expected_date: Optional[datetime] = None
    warehouse_id: Optional[int] = None
    region: Optional[str] = None
    channel: Optional[str] = None
    currency: str = "USD"
    payment_terms: int = 30
    notes: Optional[str] = None
    internal_notes: Optional[str] = None
    lines: List[SOLineCreate]


class SalesOrderUpdate(BaseModel):
    date: Optional[datetime] = None
    expected_date: Optional[datetime] = None
    warehouse_id: Optional[int] = None
    region: Optional[str] = None
    channel: Optional[str] = None
    currency: Optional[str] = None
    payment_terms: Optional[int] = None
    notes: Optional[str] = None
    internal_notes: Optional[str] = None
    lines: Optional[List[SOLineCreate]] = None


class SalesOrderResponse(BaseModel):
    id: int
    tenant_id: int
    customer_id: int
    number: str
    date: Optional[datetime] = None
    expected_date: Optional[datetime] = None
    state: OrderState
    warehouse_id: Optional[int] = None
    region: Optional[str] = None
    channel: Optional[str] = None
    subtotal: Decimal
    discount_total: Decimal
    tax_amount: Decimal
    total: Decimal
    currency: str
    payment_terms: int
    notes: Optional[str] = None
    lines: List[SOLineResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Shipment
class ShipOrderRequest(BaseModel):
    tracking_number: Optional[str] = None
    carrier: Optional[str] = None
    estimated_delivery: Optional[datetime] = None
    notes: Optional[str] = None


class ShipmentResponse(BaseModel):
    id: int
    tenant_id: int
    order_id: int
    date: Optional[datetime] = None
    tracking_number: Optional[str] = None
    carrier: Optional[str] = None
    state: ShipmentState
    estimated_delivery: Optional[datetime] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Dashboard
class MonthlyRevenue(BaseModel):
    month: str
    revenue: Decimal
    orders_count: int


class DashboardStats(BaseModel):
    total_revenue: Decimal
    orders_count: int
    customers_count: int
    avg_order_value: Decimal
    monthly_revenue: List[MonthlyRevenue]


class RegionSales(BaseModel):
    region: str
    total_revenue: Decimal
    orders_count: int


# Price calculation
class PriceCalculation(BaseModel):
    product_id: int
    customer_id: int
    quantity: Decimal
    base_price: Decimal
    discount_percent: Decimal
    final_price: Decimal
    price_list_name: Optional[str] = None


# Filters
class SalesOrderFilter(BaseModel):
    state: Optional[OrderState] = None
    region: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    customer_id: Optional[int] = None


class CustomerFilter(BaseModel):
    segment: Optional[CustomerSegment] = None
    region: Optional[str] = None
    assigned_to: Optional[int] = None
    search: Optional[str] = None
