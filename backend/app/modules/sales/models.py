from sqlalchemy import Column, Integer, String, Boolean, Numeric, DateTime, Text, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin
import enum


class CustomerType(str, enum.Enum):
    B2B = "b2b"
    B2C = "b2c"


class CustomerSegment(str, enum.Enum):
    VIP = "vip"
    REGULAR = "regular"
    NEW = "new"
    AT_RISK = "at_risk"


class OrderState(str, enum.Enum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    PICKING = "picking"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class ShipmentState(str, enum.Enum):
    PENDING = "pending"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    RETURNED = "returned"


class PriceList(Base, TimestampMixin):
    __tablename__ = "price_lists"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_to = Column(DateTime(timezone=True), nullable=True)
    is_default = Column(Boolean, default=False, nullable=False)

    items = relationship("PriceListItem", back_populates="price_list", cascade="all, delete-orphan")
    customers = relationship("Customer", back_populates="price_list")


class PriceListItem(Base):
    __tablename__ = "price_list_items"

    id = Column(Integer, primary_key=True)
    price_list_id = Column(Integer, ForeignKey("price_lists.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True, index=True)
    category_id = Column(Integer, ForeignKey("product_categories.id"), nullable=True)
    min_qty = Column(Numeric(12, 4), default=1, nullable=False)
    price = Column(Numeric(12, 4), nullable=True)
    discount_percent = Column(Numeric(5, 2), default=0, nullable=False)

    price_list = relationship("PriceList", back_populates="items")


class Customer(Base, TimestampMixin):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    mobile = Column(String(50), nullable=True)
    type = Column(SAEnum(CustomerType), default=CustomerType.B2B, nullable=False)
    segment = Column(SAEnum(CustomerSegment), default=CustomerSegment.REGULAR, nullable=False)
    region = Column(String(100), nullable=True, index=True)
    country = Column(String(100), nullable=True, index=True)
    city = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    tax_id = Column(String(50), nullable=True)
    credit_limit = Column(Numeric(14, 2), default=0, nullable=False)
    payment_terms = Column(Integer, default=30, nullable=False)
    price_list_id = Column(Integer, ForeignKey("price_lists.id"), nullable=True)
    loyalty_points = Column(Integer, default=0, nullable=False)
    tags = Column(JSON, default=list, nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    sap_id = Column(String(20), nullable=True, index=True)

    price_list = relationship("PriceList", back_populates="customers")
    orders = relationship("SalesOrder", back_populates="customer")


class SalesOrder(Base, TimestampMixin):
    __tablename__ = "sales_orders"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    number = Column(String(50), nullable=False, index=True)
    date = Column(DateTime(timezone=True), nullable=True)
    expected_date = Column(DateTime(timezone=True), nullable=True)
    state = Column(SAEnum(OrderState), default=OrderState.DRAFT, nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    region = Column(String(100), nullable=True)
    channel = Column(String(50), nullable=True)
    subtotal = Column(Numeric(14, 2), default=0, nullable=False)
    discount_total = Column(Numeric(14, 2), default=0, nullable=False)
    tax_amount = Column(Numeric(14, 2), default=0, nullable=False)
    total = Column(Numeric(14, 2), default=0, nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    payment_terms = Column(Integer, default=30, nullable=False)
    notes = Column(Text, nullable=True)
    internal_notes = Column(Text, nullable=True)
    sap_order_id = Column(String(20), nullable=True, index=True)

    customer = relationship("Customer", back_populates="orders")
    lines = relationship("SalesOrderLine", back_populates="order", cascade="all, delete-orphan")
    shipments = relationship("Shipment", back_populates="order")


class SalesOrderLine(Base):
    __tablename__ = "sales_order_lines"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("sales_orders.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    description = Column(String(500), nullable=True)
    qty = Column(Numeric(12, 4), nullable=False)
    unit_price = Column(Numeric(12, 4), nullable=False)
    discount_percent = Column(Numeric(5, 2), default=0, nullable=False)
    discount_amount = Column(Numeric(12, 4), default=0, nullable=False)
    tax_rate = Column(Numeric(5, 2), default=0, nullable=False)
    subtotal = Column(Numeric(14, 2), nullable=False)
    promotion_id = Column(Integer, ForeignKey("promotions.id"), nullable=True)

    order = relationship("SalesOrder", back_populates="lines")


class Shipment(Base, TimestampMixin):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("sales_orders.id"), nullable=False, index=True)
    date = Column(DateTime(timezone=True), nullable=True)
    tracking_number = Column(String(200), nullable=True)
    carrier = Column(String(100), nullable=True)
    state = Column(SAEnum(ShipmentState), default=ShipmentState.PENDING, nullable=False)
    estimated_delivery = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)

    order = relationship("SalesOrder", back_populates="shipments")
