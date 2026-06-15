from sqlalchemy import Column, Integer, String, Boolean, Numeric, DateTime, Text, JSON, ForeignKey, UniqueConstraint, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin
import enum


class LocationType(str, enum.Enum):
    SUPPLIER = "supplier"
    CUSTOMER = "customer"
    INTERNAL = "internal"
    TRANSIT = "transit"
    VIRTUAL = "virtual"


class StockMoveState(str, enum.Enum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    DONE = "done"
    CANCELLED = "cancelled"


class ProductCategory(Base, TimestampMixin):
    __tablename__ = "product_categories"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    parent_id = Column(Integer, ForeignKey("product_categories.id"), nullable=True)
    description = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)

    parent = relationship("ProductCategory", remote_side="ProductCategory.id", back_populates="children")
    children = relationship("ProductCategory", back_populates="parent")
    products = relationship("Product", back_populates="category")


class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    sku = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category_id = Column(Integer, ForeignKey("product_categories.id"), nullable=True, index=True)
    unit_of_measure = Column(String(50), default="unit", nullable=False)
    cost = Column(Numeric(12, 4), default=0, nullable=False)
    price = Column(Numeric(12, 4), default=0, nullable=False)
    weight = Column(Numeric(10, 3), nullable=True)
    volume = Column(Numeric(10, 3), nullable=True)
    image_url = Column(String(500), nullable=True)
    barcode = Column(String(100), nullable=True, index=True)
    track_inventory = Column(Boolean, default=True, nullable=False)
    reorder_point = Column(Numeric(12, 4), nullable=True)
    tags = Column(JSON, default=list, nullable=False)
    attributes = Column(JSON, default=dict, nullable=False)
    sap_material_number = Column(String(40), nullable=True, index=True)

    category = relationship("ProductCategory", back_populates="products")
    stock_quants = relationship("StockQuant", back_populates="product")
    stock_moves = relationship("StockMove", back_populates="product")
    lots = relationship("Lot", back_populates="product")


class Warehouse(Base, TimestampMixin):
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(20), nullable=False)
    address = Column(Text, nullable=True)
    region = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    manager_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    locations = relationship("Location", back_populates="warehouse")


class Location(Base, TimestampMixin):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True, index=True)
    name = Column(String(255), nullable=False)
    full_name = Column(String(500), nullable=True)
    type = Column(SAEnum(LocationType), nullable=False)
    parent_id = Column(Integer, ForeignKey("locations.id"), nullable=True)

    warehouse = relationship("Warehouse", back_populates="locations")
    parent = relationship("Location", remote_side="Location.id", back_populates="children")
    children = relationship("Location", back_populates="parent")
    stock_quants = relationship("StockQuant", back_populates="location")


class StockMove(Base, TimestampMixin):
    __tablename__ = "stock_moves"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=True)
    from_location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    to_location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    qty = Column(Numeric(12, 4), nullable=False)
    done_qty = Column(Numeric(12, 4), default=0, nullable=False)
    reference = Column(String(200), nullable=True)
    origin = Column(String(200), nullable=True)
    date = Column(DateTime(timezone=True), nullable=True)
    state = Column(SAEnum(StockMoveState), default=StockMoveState.DRAFT, nullable=False)

    product = relationship("Product", back_populates="stock_moves")
    lot = relationship("Lot")
    from_location = relationship("Location", foreign_keys=[from_location_id])
    to_location = relationship("Location", foreign_keys=[to_location_id])


class StockQuant(Base):
    __tablename__ = "stock_quants"
    __table_args__ = (UniqueConstraint("product_id", "location_id", "lot_id", name="uq_stock_quant"),)

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    lot_id = Column(Integer, ForeignKey("lots.id"), nullable=True)
    qty = Column(Numeric(12, 4), default=0, nullable=False)
    reserved_qty = Column(Numeric(12, 4), default=0, nullable=False)

    product = relationship("Product", back_populates="stock_quants")
    location = relationship("Location", back_populates="stock_quants")
    lot = relationship("Lot")

    @property
    def available_qty(self):
        return self.qty - self.reserved_qty


class Lot(Base, TimestampMixin):
    __tablename__ = "lots"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    expiry_date = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)

    product = relationship("Product", back_populates="lots")
