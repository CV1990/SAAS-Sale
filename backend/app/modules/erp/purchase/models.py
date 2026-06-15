import enum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Text, Numeric, Date, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin


class SupplierStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    blocked = "blocked"


class PurchaseOrderStatus(str, enum.Enum):
    draft = "draft"
    sent = "sent"
    confirmed = "confirmed"
    received = "received"
    cancelled = "cancelled"


class GoodsReceiptStatus(str, enum.Enum):
    draft = "draft"
    done = "done"
    cancelled = "cancelled"


class Supplier(Base, TimestampMixin):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=True, index=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    mobile = Column(String(50), nullable=True)
    website = Column(String(255), nullable=True)
    country = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    tax_id = Column(String(100), nullable=True)
    payment_terms = Column(Integer, default=30)  # days
    currency = Column(String(10), default="USD")
    status = Column(SAEnum(SupplierStatus), default=SupplierStatus.active, nullable=False)
    notes = Column(Text, nullable=True)
    contact_person = Column(String(255), nullable=True)
    bank_info = Column(JSON, default=dict)
    rating = Column(Numeric(3, 2), nullable=True)

    purchase_orders = relationship("PurchaseOrder", back_populates="supplier")


class PurchaseOrder(Base, TimestampMixin):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    number = Column(String(50), nullable=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    status = Column(SAEnum(PurchaseOrderStatus), default=PurchaseOrderStatus.draft, nullable=False)
    order_date = Column(Date, nullable=True)
    expected_date = Column(Date, nullable=True)
    currency = Column(String(10), default="USD")
    subtotal = Column(Numeric(15, 2), default=0)
    tax_amount = Column(Numeric(15, 2), default=0)
    total = Column(Numeric(15, 2), default=0)
    notes = Column(Text, nullable=True)
    shipping_address = Column(Text, nullable=True)
    payment_terms = Column(Integer, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    confirmed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    tags = Column(JSON, default=list)

    supplier = relationship("Supplier", back_populates="purchase_orders")
    lines = relationship("PurchaseOrderLine", back_populates="order", cascade="all, delete-orphan")
    receipts = relationship("GoodsReceipt", back_populates="purchase_order")


class PurchaseOrderLine(Base):
    __tablename__ = "purchase_order_lines"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=False)
    product_id = Column(Integer, nullable=True)
    description = Column(Text, nullable=False)
    quantity = Column(Numeric(15, 4), nullable=False)
    unit_price = Column(Numeric(15, 2), nullable=False)
    discount = Column(Numeric(5, 2), default=0)
    tax_rate = Column(Numeric(5, 2), default=0)
    subtotal = Column(Numeric(15, 2), default=0)
    received_qty = Column(Numeric(15, 4), default=0)
    uom = Column(String(50), nullable=True)

    order = relationship("PurchaseOrder", back_populates="lines")


class GoodsReceipt(Base, TimestampMixin):
    __tablename__ = "goods_receipts"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=False)
    number = Column(String(50), nullable=True, index=True)
    status = Column(SAEnum(GoodsReceiptStatus), default=GoodsReceiptStatus.draft, nullable=False)
    receipt_date = Column(Date, nullable=True)
    warehouse_id = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    received_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    purchase_order = relationship("PurchaseOrder", back_populates="receipts")
    lines = relationship("GoodsReceiptLine", back_populates="receipt", cascade="all, delete-orphan")


class GoodsReceiptLine(Base):
    __tablename__ = "goods_receipt_lines"

    id = Column(Integer, primary_key=True, index=True)
    receipt_id = Column(Integer, ForeignKey("goods_receipts.id"), nullable=False)
    purchase_order_line_id = Column(Integer, ForeignKey("purchase_order_lines.id"), nullable=True)
    product_id = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    quantity_ordered = Column(Numeric(15, 4), default=0)
    quantity_received = Column(Numeric(15, 4), nullable=False)
    uom = Column(String(50), nullable=True)
    location_id = Column(Integer, nullable=True)
    lot_number = Column(String(100), nullable=True)

    receipt = relationship("GoodsReceipt", back_populates="lines")
