from sqlalchemy import Column, Integer, String, Boolean, Numeric, DateTime, Text, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin
import enum


class PromotionType(str, enum.Enum):
    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"
    BUY_X_GET_Y = "buy_x_get_y"
    BUNDLE = "bundle"
    FREE_SHIPPING = "free_shipping"
    TIERED = "tiered"
    FREE_PRODUCT = "free_product"


class PromotionStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class ConditionType(str, enum.Enum):
    REGION = "region"
    CUSTOMER_SEGMENT = "customer_segment"
    CUSTOMER_TAG = "customer_tag"
    CUSTOMER_TYPE = "customer_type"
    PRODUCT = "product"
    PRODUCT_CATEGORY = "product_category"
    PRODUCT_TAG = "product_tag"
    MIN_ORDER_VALUE = "min_order_value"
    MIN_ORDER_QTY = "min_order_qty"
    MIN_PRODUCT_QTY = "min_product_qty"
    DATE_RANGE = "date_range"
    DAY_OF_WEEK = "day_of_week"
    TIME_OF_DAY = "time_of_day"
    PAYMENT_METHOD = "payment_method"
    CHANNEL = "channel"
    FIRST_ORDER = "first_order"
    LOYALTY_POINTS_MIN = "loyalty_points_min"
    WAREHOUSE = "warehouse"
    SALES_REP = "sales_rep"


class ConditionOperator(str, enum.Enum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    IN = "in"
    NOT_IN = "not_in"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    BETWEEN = "between"
    CONTAINS = "contains"


class DiscountType(str, enum.Enum):
    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"
    FIXED_PRICE = "fixed_price"
    BUY_X_GET_Y = "buy_x_get_y"
    FREE_PRODUCT = "free_product"
    TIERED = "tiered"


class DiscountScope(str, enum.Enum):
    ORDER = "order"
    SPECIFIC_PRODUCTS = "specific_products"
    SPECIFIC_CATEGORIES = "specific_categories"
    CHEAPEST_ITEM = "cheapest_item"
    MOST_EXPENSIVE_ITEM = "most_expensive_item"


class Promotion(Base, TimestampMixin):
    __tablename__ = "promotions"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    code = Column(String(100), index=True)  # promo code, nullable for auto-apply
    type = Column(SAEnum(PromotionType), nullable=False)
    status = Column(SAEnum(PromotionStatus), default=PromotionStatus.DRAFT, nullable=False)
    priority = Column(Integer, default=10, nullable=False)  # higher = higher priority
    is_combinable = Column(Boolean, default=False, nullable=False)
    max_uses_total = Column(Integer, nullable=True)
    max_uses_per_customer = Column(Integer, nullable=True)
    current_uses = Column(Integer, default=0, nullable=False)
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_to = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    conditions = relationship("PromotionCondition", back_populates="promotion", cascade="all, delete-orphan")
    discounts = relationship("PromotionDiscount", back_populates="promotion", cascade="all, delete-orphan")
    regions = relationship("PromotionRegion", back_populates="promotion", cascade="all, delete-orphan")
    applications = relationship("PromotionApplication", back_populates="promotion")


class PromotionCondition(Base):
    __tablename__ = "promotion_conditions"

    id = Column(Integer, primary_key=True)
    promotion_id = Column(Integer, ForeignKey("promotions.id"), nullable=False, index=True)
    condition_group = Column(Integer, default=0, nullable=False)  # same group = AND, different group = OR
    condition_type = Column(SAEnum(ConditionType), nullable=False)
    operator = Column(SAEnum(ConditionOperator), nullable=False)
    value = Column(JSON, nullable=False)  # flexible: string/number/list/object
    negate = Column(Boolean, default=False, nullable=False)

    promotion = relationship("Promotion", back_populates="conditions")


class PromotionDiscount(Base):
    __tablename__ = "promotion_discounts"

    id = Column(Integer, primary_key=True)
    promotion_id = Column(Integer, ForeignKey("promotions.id"), nullable=False, index=True)
    discount_type = Column(SAEnum(DiscountType), nullable=False)
    discount_value = Column(Numeric(10, 4), nullable=True)
    max_discount_amount = Column(Numeric(10, 2), nullable=True)
    buy_quantity = Column(Integer, nullable=True)
    get_quantity = Column(Integer, nullable=True)
    get_product_id = Column(Integer, nullable=True)
    get_discount_percent = Column(Numeric(5, 2), default=100.0)
    free_product_id = Column(Integer, nullable=True)
    free_quantity = Column(Integer, nullable=True)
    tiers = Column(JSON, nullable=True)  # [{min_qty: 10, discount: 5}, ...]
    applies_to = Column(SAEnum(DiscountScope), default=DiscountScope.ORDER)
    applies_to_product_ids = Column(JSON, nullable=True)
    applies_to_category_ids = Column(JSON, nullable=True)

    promotion = relationship("Promotion", back_populates="discounts")


class PromotionRegion(Base):
    __tablename__ = "promotion_regions"

    id = Column(Integer, primary_key=True)
    promotion_id = Column(Integer, ForeignKey("promotions.id"), nullable=False, index=True)
    region_type = Column(String(50), nullable=False)  # country/state/city/territory
    region_code = Column(String(100), nullable=False)
    region_name = Column(String(255), nullable=True)

    promotion = relationship("Promotion", back_populates="regions")


class PromotionApplication(Base):
    __tablename__ = "promotion_applications"

    id = Column(Integer, primary_key=True)
    promotion_id = Column(Integer, ForeignKey("promotions.id"), nullable=False, index=True)
    order_id = Column(Integer, nullable=True, index=True)
    customer_id = Column(Integer, nullable=True, index=True)
    applied_at = Column(DateTime(timezone=True), nullable=False)
    discount_amount = Column(Numeric(10, 2), nullable=False)
    conditions_matched = Column(JSON, nullable=True)
    applied_by_rule = Column(Text, nullable=True)

    promotion = relationship("Promotion", back_populates="applications")
