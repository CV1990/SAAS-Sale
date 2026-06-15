import enum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Text, Numeric, Date, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin


class CustomerSegment(str, enum.Enum):
    vip = "vip"
    regular = "regular"
    new = "new"
    at_risk = "at_risk"


class CustomerType(str, enum.Enum):
    b2b = "b2b"
    b2c = "b2c"


class OrderState(str, enum.Enum):
    draft = "draft"
    confirmed = "confirmed"
    processing = "processing"
    shipped = "shipped"
    delivered = "delivered"
    cancelled = "cancelled"
    returned = "returned"


class ShipmentStatus(str, enum.Enum):
    pending = "pending"
    in_transit = "in_transit"
    delivered = "delivered"
    failed = "failed"
    returned = "returned"


class PriceList(Base, TimestampMixin):
    __tablename__ = "price_lists"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    currency = Column(String(10), default="USD")
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    discount_percent = Column(Numeric(5, 2), default=0)
    min_qty = Column(Numeric(15, 4), default=0)
    description = Column(Text, nullable=True)

    items = relationship("PriceListItem", back_populates="price_list", cascade="all, delete-orphan")


class PriceListItem(Base):
    __tablename__ = "price_list_items"

    id = Column(Integer, primary_key=True, index=True)
    price_list_id = Column(Integer, ForeignKey("price_lists.id"), nullable=False)
    product_id = Column(Integer, nullable=False)
    min_qty = Column(Numeric(15, 4), default=1)
    price = Column(Numeric(15, 2), nullable=False)
    discount_percent = Column(Numeric(5, 2), default=0)

    price_list = relationship("PriceList", back_populates="items")


class Customer(Base, TimestampMixin):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=True, index=True)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(50), nullable=True)
    mobile = Column(String(50), nullable=True)
    type = Column(SAEnum(CustomerType), default=CustomerType.b2b, nullable=False)
    segment = Column(SAEnum(CustomerSegment), default=CustomerSegment.new, nullable=False)
    region = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    tax_id = Column(String(100), nullable=True)
    website = Column(String(255), nullable=True)
    credit_limit = Column(Numeric(15, 2), nullable=True)
    payment_terms = Column(Integer, default=30)
    currency = Column(String(10), default="USD")
    price_list_id = Column(Integer, ForeignKey("price_lists.id"), nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    tags = Column(JSON, default=list)
    notes = Column(Text, nullable=True)
    contact_id = Column(Integer, nullable=True)  # Link to CRM contact

    orders = relationship("SalesOrder", back_populates="customer")


class SalesOrder(Base, TimestampMixin):
    __tablename__ = "sales_orders"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    number = Column(String(50), nullable=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    state = Column(SAEnum(OrderState), default=OrderState.draft, nullable=False)
    order_date = Column(Date, nullable=True)
    delivery_date = Column(Date, nullable=True)
    currency = Column(String(10), default="USD")
    price_list_id = Column(Integer, ForeignKey("price_lists.id"), nullable=True)
    subtotal = Column(Numeric(15, 2), default=0)
    discount_amount = Column(Numeric(15, 2), default=0)
    tax_amount = Column(Numeric(15, 2), default=0)
    total = Column(Numeric(15, 2), default=0)
    region = Column(String(100), nullable=True)
    shipping_address = Column(Text, nullable=True)
    billing_address = Column(Text, nullable=True)
    payment_terms = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    tags = Column(JSON, default=list)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    cancel_reason = Column(Text, nullable=True)

    customer = relationship("Customer", back_populates="orders")
    lines = relationship("SalesOrderLine", back_populates="order", cascade="all, delete-orphan")
    shipments = relationship("Shipment", back_populates="order")


class SalesOrderLine(Base):
    __tablename__ = "sales_order_lines"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("sales_orders.id"), nullable=False)
    product_id = Column(Integer, nullable=True)
    description = Column(Text, nullable=False)
    quantity = Column(Numeric(15, 4), nullable=False)
    unit_price = Column(Numeric(15, 2), nullable=False)
    discount_percent = Column(Numeric(5, 2), default=0)
    tax_rate = Column(Numeric(5, 2), default=0)
    subtotal = Column(Numeric(15, 2), default=0)
    delivered_qty = Column(Numeric(15, 4), default=0)
    uom = Column(String(50), nullable=True)

    order = relationship("SalesOrder", back_populates="lines")


class Shipment(Base, TimestampMixin):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("sales_orders.id"), nullable=False)
    number = Column(String(50), nullable=True, index=True)
    status = Column(SAEnum(ShipmentStatus), default=ShipmentStatus.pending, nullable=False)
    carrier = Column(String(100), nullable=True)
    tracking_number = Column(String(255), nullable=True)
    ship_date = Column(Date, nullable=True)
    estimated_delivery = Column(Date, nullable=True)
    actual_delivery = Column(Date, nullable=True)
    shipping_address = Column(Text, nullable=True)
    weight = Column(Numeric(10, 4), nullable=True)
    notes = Column(Text, nullable=True)

    order = relationship("SalesOrder", back_populates="shipments")
