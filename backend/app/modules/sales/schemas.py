from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime, date
from decimal import Decimal
from app.modules.sales.models import CustomerSegment, CustomerType, OrderState, ShipmentStatus


# Price List schemas
class PriceListItemCreate(BaseModel):
    product_id: int
    min_qty: Decimal = Decimal("1")
    price: Decimal = Field(..., gt=0)
    discount_percent: Decimal = Decimal("0")


class PriceListItemResponse(BaseModel):
    id: int
    price_list_id: int
    product_id: int
    min_qty: Decimal
    price: Decimal
    discount_percent: Decimal

    model_config = {"from_attributes": True}


class PriceListCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    currency: str = "USD"
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    discount_percent: Decimal = Decimal("0")
    min_qty: Decimal = Decimal("0")
    description: Optional[str] = None
    items: List[PriceListItemCreate] = []


class PriceListUpdate(BaseModel):
    name: Optional[str] = None
    currency: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    discount_percent: Optional[Decimal] = None
    min_qty: Optional[Decimal] = None
    description: Optional[str] = None


class PriceListResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    currency: str
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    discount_percent: Decimal
    min_qty: Decimal
    description: Optional[str] = None
    items: List[PriceListItemResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Customer schemas
class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    type: CustomerType = CustomerType.b2b
    segment: CustomerSegment = CustomerSegment.new
    region: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    website: Optional[str] = None
    credit_limit: Optional[Decimal] = None
    payment_terms: int = 30
    currency: str = "USD"
    price_list_id: Optional[int] = None
    assigned_to: Optional[int] = None
    tags: Optional[List[str]] = []
    notes: Optional[str] = None
    contact_id: Optional[int] = None


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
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
    website: Optional[str] = None
    credit_limit: Optional[Decimal] = None
    payment_terms: Optional[int] = None
    currency: Optional[str] = None
    price_list_id: Optional[int] = None
    assigned_to: Optional[int] = None
    tags: Optional[List[str]] = None
    notes: Optional[str] = None


class CustomerResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    code: Optional[str] = None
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
    website: Optional[str] = None
    credit_limit: Optional[Decimal] = None
    payment_terms: int
    currency: str
    price_list_id: Optional[int] = None
    assigned_to: Optional[int] = None
    tags: Optional[List[Any]] = []
    notes: Optional[str] = None
    contact_id: Optional[int] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Sales Order Line schemas
class SalesOrderLineCreate(BaseModel):
    product_id: Optional[int] = None
    description: str
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    discount_percent: Decimal = Decimal("0")
    tax_rate: Decimal = Decimal("0")
    uom: Optional[str] = None


class SalesOrderLineResponse(BaseModel):
    id: int
    order_id: int
    product_id: Optional[int] = None
    description: str
    quantity: Decimal
    unit_price: Decimal
    discount_percent: Decimal
    tax_rate: Decimal
    subtotal: Decimal
    delivered_qty: Decimal
    uom: Optional[str] = None

    model_config = {"from_attributes": True}


# Sales Order schemas
class SalesOrderCreate(BaseModel):
    customer_id: int
    order_date: Optional[date] = None
    delivery_date: Optional[date] = None
    currency: str = "USD"
    price_list_id: Optional[int] = None
    region: Optional[str] = None
    shipping_address: Optional[str] = None
    billing_address: Optional[str] = None
    payment_terms: Optional[int] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = []
    assigned_to: Optional[int] = None
    lines: List[SalesOrderLineCreate] = []


class SalesOrderUpdate(BaseModel):
    customer_id: Optional[int] = None
    order_date: Optional[date] = None
    delivery_date: Optional[date] = None
    currency: Optional[str] = None
    price_list_id: Optional[int] = None
    region: Optional[str] = None
    shipping_address: Optional[str] = None
    billing_address: Optional[str] = None
    payment_terms: Optional[int] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None
    assigned_to: Optional[int] = None


class SalesOrderResponse(BaseModel):
    id: int
    tenant_id: int
    number: Optional[str] = None
    customer_id: int
    state: OrderState
    order_date: Optional[date] = None
    delivery_date: Optional[date] = None
    currency: str
    price_list_id: Optional[int] = None
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total: Decimal
    region: Optional[str] = None
    shipping_address: Optional[str] = None
    billing_address: Optional[str] = None
    payment_terms: Optional[int] = None
    notes: Optional[str] = None
    tags: Optional[List[Any]] = []
    assigned_to: Optional[int] = None
    confirmed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    cancel_reason: Optional[str] = None
    lines: List[SalesOrderLineResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Shipment schemas
class ShipOrderRequest(BaseModel):
    tracking_number: Optional[str] = None
    carrier: Optional[str] = None
    ship_date: Optional[date] = None
    estimated_delivery: Optional[date] = None
    shipping_address: Optional[str] = None
    notes: Optional[str] = None


class ShipmentResponse(BaseModel):
    id: int
    tenant_id: int
    order_id: int
    number: Optional[str] = None
    status: ShipmentStatus
    carrier: Optional[str] = None
    tracking_number: Optional[str] = None
    ship_date: Optional[date] = None
    estimated_delivery: Optional[date] = None
    actual_delivery: Optional[date] = None
    shipping_address: Optional[str] = None
    weight: Optional[Decimal] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Dashboard stats
class MonthlyRevenue(BaseModel):
    month: str
    revenue: Decimal
    orders_count: int


class DashboardStats(BaseModel):
    total_revenue: Decimal
    total_orders: int
    total_customers: int
    avg_order_value: Decimal
    monthly_revenue: List[MonthlyRevenue]


class RegionalSales(BaseModel):
    region: str
    total_revenue: Decimal
    orders_count: int
    customers_count: int


class PriceCalculation(BaseModel):
    product_id: int
    customer_id: int
    quantity: Decimal
    base_price: Optional[Decimal] = None
    discount_percent: Decimal = Decimal("0")
    final_price: Decimal
    price_list_name: Optional[str] = None


class CustomerFilter(BaseModel):
    segment: Optional[CustomerSegment] = None
    region: Optional[str] = None
    assigned_to: Optional[int] = None
    search: Optional[str] = None


class SalesOrderFilter(BaseModel):
    state: Optional[OrderState] = None
    region: Optional[str] = None
    customer_id: Optional[int] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


class RegionSales(BaseModel):
    region: str
    total_revenue: Decimal
    orders_count: int
