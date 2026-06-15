import enum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Text, Numeric, UniqueConstraint, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin


class ProductType(str, enum.Enum):
    product = "product"
    service = "service"
    consumable = "consumable"


class StockMoveState(str, enum.Enum):
    draft = "draft"
    confirmed = "confirmed"
    done = "done"
    cancelled = "cancelled"


class StockMoveType(str, enum.Enum):
    receipt = "receipt"
    delivery = "delivery"
    internal = "internal"
    adjustment = "adjustment"
    return_in = "return_in"
    return_out = "return_out"


class ProductCategory(Base, TimestampMixin):
    __tablename__ = "product_categories"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=True)
    parent_id = Column(Integer, ForeignKey("product_categories.id"), nullable=True)
    description = Column(Text, nullable=True)

    parent = relationship("ProductCategory", remote_side=[id], backref="children")
    products = relationship("Product", back_populates="category")


class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=True, index=True)
    barcode = Column(String(100), nullable=True, index=True)
    description = Column(Text, nullable=True)
    type = Column(SAEnum(ProductType), default=ProductType.product, nullable=False)
    category_id = Column(Integer, ForeignKey("product_categories.id"), nullable=True)
    uom = Column(String(50), default="unit")
    purchase_uom = Column(String(50), nullable=True)
    sale_price = Column(Numeric(15, 2), nullable=True)
    cost_price = Column(Numeric(15, 2), nullable=True)
    currency = Column(String(10), default="USD")
    weight = Column(Numeric(10, 4), nullable=True)
    volume = Column(Numeric(10, 4), nullable=True)
    reorder_point = Column(Numeric(15, 4), nullable=True)
    reorder_qty = Column(Numeric(15, 4), nullable=True)
    tags = Column(JSON, default=list)
    image_url = Column(String(500), nullable=True)
    is_tracked = Column(Boolean, default=True)
    is_sellable = Column(Boolean, default=True)
    is_purchasable = Column(Boolean, default=True)
    tax_id = Column(Integer, nullable=True)

    category = relationship("ProductCategory", back_populates="products")
    stock_quants = relationship("StockQuant", back_populates="product")
    lots = relationship("Lot", back_populates="product")


class Warehouse(Base, TimestampMixin):
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(20), nullable=False)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    manager_id = Column(Integer, nullable=True)
    phone = Column(String(50), nullable=True)

    locations = relationship("Location", back_populates="warehouse", foreign_keys="Location.warehouse_id")


class Location(Base, TimestampMixin):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)
    name = Column(String(255), nullable=False)
    complete_name = Column(String(500), nullable=True)
    parent_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    barcode = Column(String(100), nullable=True)
    is_virtual = Column(Boolean, default=False)
    usage = Column(String(50), default="internal")  # internal, customer, supplier, inventory, production

    warehouse = relationship("Warehouse", back_populates="locations", foreign_keys=[warehouse_id])
    parent = relationship("Location", remote_side=[id], backref="children")
    stock_quants = relationship("StockQuant", back_populates="location")


class StockMove(Base, TimestampMixin):
    __tablename__ = "stock_moves"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=True)
    source_location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    dest_location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    quantity = Column(Numeric(15, 4), nullable=False)
    uom = Column(String(50), default="unit")
    state = Column(SAEnum(StockMoveState), default=StockMoveState.draft, nullable=False)
    move_type = Column(SAEnum(StockMoveType), default=StockMoveType.internal, nullable=False)
    reference = Column(String(255), nullable=True)
    scheduled_date = Column(DateTime(timezone=True), nullable=True)
    done_at = Column(DateTime(timezone=True), nullable=True)
    origin = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    unit_cost = Column(Numeric(15, 2), nullable=True)

    product = relationship("Product")
    lot = relationship("Lot", foreign_keys=[lot_id])
    source_location = relationship("Location", foreign_keys=[source_location_id])
    dest_location = relationship("Location", foreign_keys=[dest_location_id])


class StockQuant(Base):
    __tablename__ = "stock_quants"
    __table_args__ = (
        UniqueConstraint("product_id", "location_id", "lot_id", name="uq_stock_quant"),
    )

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=True)
    quantity = Column(Numeric(15, 4), default=0, nullable=False)
    reserved_qty = Column(Numeric(15, 4), default=0, nullable=False)
    unit_cost = Column(Numeric(15, 2), nullable=True)

    product = relationship("Product", back_populates="stock_quants")
    location = relationship("Location", back_populates="stock_quants")


class Lot(Base, TimestampMixin):
    __tablename__ = "lots"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    name = Column(String(100), nullable=False, index=True)
    expiration_date = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)

    product = relationship("Product", back_populates="lots")
