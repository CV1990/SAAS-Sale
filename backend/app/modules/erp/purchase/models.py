import enum
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, JSON,
    Text, Numeric, Enum as SAEnum, Date
)
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin


class SupplierStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    blocked = "blocked"


class POStatus(str, enum.Enum):
    draft = "draft"
    confirmed = "confirmed"
    received = "received"
    cancelled = "cancelled"
    partial = "partial"


class ReceiptStatus(str, enum.Enum):
    draft = "draft"
    done = "done"
    cancelled = "cancelled"


class Supplier(Base, TimestampMixin):
    __tablename__ = "purchase_suppliers"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    mobile = Column(String(50), nullable=True)
    country = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    tax_id = Column(String(100), nullable=True)
    bank_account = Column(String(255), nullable=True)
    payment_terms = Column(String(100), nullable=True)
    currency = Column(String(10), default="USD")
    status = Column(SAEnum(SupplierStatus), default=SupplierStatus.active)
    notes = Column(Text, nullable=True)
    rating = Column(Numeric(3, 1), nullable=True)

    purchase_orders = relationship("PurchaseOrder", back_populates="supplier")


class PurchaseOrder(Base, TimestampMixin):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    number = Column(String(50), nullable=True, index=True)
    supplier_id = Column(Integer, ForeignKey("purchase_suppliers.id"), nullable=False)
    status = Column(SAEnum(POStatus), default=POStatus.draft)
    order_date = Column(Date, nullable=True)
    expected_date = Column(Date, nullable=True)
    currency = Column(String(10), default="USD")
    amount_untaxed = Column(Numeric(15, 2), default=0)
    amount_tax = Column(Numeric(15, 2), default=0)
    amount_total = Column(Numeric(15, 2), default=0)
    notes = Column(Text, nullable=True)
    payment_terms = Column(String(100), nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    warehouse_id = Column(Integer, nullable=True)

    supplier = relationship("Supplier", back_populates="purchase_orders")
    lines = relationship("PurchaseOrderLine", back_populates="order", cascade="all, delete-orphan")
    receipts = relationship("GoodsReceipt", back_populates="order")


class PurchaseOrderLine(Base):
    __tablename__ = "purchase_order_lines"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=False)
    product_id = Column(Integer, nullable=True)
    product_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    quantity = Column(Numeric(15, 4), nullable=False)
    quantity_received = Column(Numeric(15, 4), default=0)
    unit_price = Column(Numeric(15, 4), nullable=False)
    tax_rate = Column(Numeric(5, 2), default=0)
    subtotal = Column(Numeric(15, 2), default=0)
    uom = Column(String(50), default="unit")

    order = relationship("PurchaseOrder", back_populates="lines")


class GoodsReceipt(Base, TimestampMixin):
    __tablename__ = "goods_receipts"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("purchase_orders.id"), nullable=False)
    number = Column(String(50), nullable=True, index=True)
    status = Column(SAEnum(ReceiptStatus), default=ReceiptStatus.draft)
    received_at = Column(DateTime(timezone=True), nullable=True)
    received_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    warehouse_id = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)

    order = relationship("PurchaseOrder", back_populates="receipts")
    lines = relationship("GoodsReceiptLine", back_populates="receipt", cascade="all, delete-orphan")


class GoodsReceiptLine(Base):
    __tablename__ = "goods_receipt_lines"

    id = Column(Integer, primary_key=True, index=True)
    receipt_id = Column(Integer, ForeignKey("goods_receipts.id"), nullable=False)
    order_line_id = Column(Integer, ForeignKey("purchase_order_lines.id"), nullable=True)
    product_id = Column(Integer, nullable=True)
    product_name = Column(String(255), nullable=False)
    quantity_expected = Column(Numeric(15, 4), nullable=False)
    quantity_received = Column(Numeric(15, 4), nullable=False)
    lot_number = Column(String(100), nullable=True)
    location_id = Column(Integer, nullable=True)

    receipt = relationship("GoodsReceipt", back_populates="lines")
    order_line = relationship("PurchaseOrderLine")
