from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .models import (
    ConditionOperator,
    ConditionType,
    DiscountScope,
    DiscountType,
    PromotionStatus,
    PromotionType,
)


# ---------------------------------------------------------------------------
# Condition schemas
# ---------------------------------------------------------------------------


class PromotionConditionCreate(BaseModel):
    condition_group: int = Field(default=0, ge=0, description="Conditions in the same group are AND-ed; different groups are OR-ed")
    condition_type: ConditionType
    operator: ConditionOperator
    value: Any = Field(..., description="Flexible value: string, number, list, or object depending on condition_type")
    negate: bool = False

    @field_validator("value")
    @classmethod
    def value_must_not_be_none(cls, v: Any) -> Any:
        if v is None:
            raise ValueError("Condition value must not be None")
        return v


class PromotionConditionRead(PromotionConditionCreate):
    id: int
    promotion_id: int

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Discount schemas
# ---------------------------------------------------------------------------


class TierEntry(BaseModel):
    """Single entry in a tiered discount configuration."""
    min_qty: int = Field(..., ge=1)
    discount: Optional[float] = Field(None, description="Percentage discount (0-100)")
    discount_pct: Optional[float] = Field(None, description="Alias for discount percentage")
    discount_amount: Optional[Decimal] = Field(None, description="Fixed amount discount")

    @model_validator(mode="after")
    def at_least_one_discount(self) -> "TierEntry":
        if self.discount is None and self.discount_pct is None and self.discount_amount is None:
            raise ValueError("At least one of discount, discount_pct, or discount_amount must be provided")
        return self


class PromotionDiscountCreate(BaseModel):
    discount_type: DiscountType
    discount_value: Optional[Decimal] = Field(None, ge=0)
    max_discount_amount: Optional[Decimal] = Field(None, ge=0)
    buy_quantity: Optional[int] = Field(None, ge=1)
    get_quantity: Optional[int] = Field(None, ge=1)
    get_product_id: Optional[int] = None
    get_discount_percent: Optional[Decimal] = Field(default=Decimal("100.00"), ge=0, le=100)
    free_product_id: Optional[int] = None
    free_quantity: Optional[int] = Field(None, ge=1)
    tiers: Optional[List[TierEntry]] = None
    applies_to: DiscountScope = DiscountScope.ORDER
    applies_to_product_ids: Optional[List[int]] = None
    applies_to_category_ids: Optional[List[int]] = None

    @model_validator(mode="after")
    def validate_discount_fields(self) -> "PromotionDiscountCreate":
        dt = self.discount_type
        if dt in (DiscountType.PERCENTAGE, DiscountType.FIXED_AMOUNT, DiscountType.FIXED_PRICE):
            if self.discount_value is None:
                raise ValueError(f"discount_value is required for discount_type={dt}")
        if dt == DiscountType.BUY_X_GET_Y:
            if self.buy_quantity is None or self.get_quantity is None:
                raise ValueError("buy_quantity and get_quantity are required for BUY_X_GET_Y")
        if dt == DiscountType.FREE_PRODUCT:
            if self.free_product_id is None:
                raise ValueError("free_product_id is required for FREE_PRODUCT discount")
        if dt == DiscountType.TIERED:
            if not self.tiers:
                raise ValueError("tiers must be provided for TIERED discount")
        if self.applies_to == DiscountScope.SPECIFIC_PRODUCTS and not self.applies_to_product_ids:
            raise ValueError("applies_to_product_ids required when applies_to=specific_products")
        if self.applies_to == DiscountScope.SPECIFIC_CATEGORIES and not self.applies_to_category_ids:
            raise ValueError("applies_to_category_ids required when applies_to=specific_categories")
        return self


class PromotionDiscountRead(PromotionDiscountCreate):
    id: int
    promotion_id: int

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Region schemas
# ---------------------------------------------------------------------------


class PromotionRegionCreate(BaseModel):
    region_type: str = Field(..., max_length=50, description="country / state / city / territory")
    region_code: str = Field(..., max_length=100)
    region_name: Optional[str] = Field(None, max_length=255)


class PromotionRegionRead(PromotionRegionCreate):
    id: int
    promotion_id: int

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Promotion CRUD schemas
# ---------------------------------------------------------------------------


class PromotionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    code: Optional[str] = Field(None, max_length=100, description="Promo code; leave blank for auto-apply promotions")
    type: PromotionType
    status: PromotionStatus = PromotionStatus.DRAFT
    priority: int = Field(default=10, ge=0, le=1000)
    is_combinable: bool = False
    max_uses_total: Optional[int] = Field(None, ge=1)
    max_uses_per_customer: Optional[int] = Field(None, ge=1)
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None

    conditions: List[PromotionConditionCreate] = Field(default_factory=list)
    discounts: List[PromotionDiscountCreate] = Field(..., min_length=1)
    regions: List[PromotionRegionCreate] = Field(default_factory=list)

    @model_validator(mode="after")
    def valid_date_range(self) -> "PromotionCreate":
        if self.valid_from and self.valid_to and self.valid_from >= self.valid_to:
            raise ValueError("valid_from must be before valid_to")
        return self

    @field_validator("code")
    @classmethod
    def code_uppercase(cls, v: Optional[str]) -> Optional[str]:
        return v.upper().strip() if v else v


class PromotionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    code: Optional[str] = Field(None, max_length=100)
    type: Optional[PromotionType] = None
    status: Optional[PromotionStatus] = None
    priority: Optional[int] = Field(None, ge=0, le=1000)
    is_combinable: Optional[bool] = None
    max_uses_total: Optional[int] = Field(None, ge=1)
    max_uses_per_customer: Optional[int] = Field(None, ge=1)
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None

    @field_validator("code")
    @classmethod
    def code_uppercase(cls, v: Optional[str]) -> Optional[str]:
        return v.upper().strip() if v else v


class PromotionRead(BaseModel):
    id: int
    tenant_id: int
    name: str
    description: Optional[str]
    code: Optional[str]
    type: PromotionType
    status: PromotionStatus
    priority: int
    is_combinable: bool
    max_uses_total: Optional[int]
    max_uses_per_customer: Optional[int]
    current_uses: int
    valid_from: Optional[datetime]
    valid_to: Optional[datetime]
    created_by: Optional[int]
    created_at: datetime
    updated_at: datetime

    conditions: List[PromotionConditionRead] = []
    discounts: List[PromotionDiscountRead] = []
    regions: List[PromotionRegionRead] = []

    model_config = ConfigDict(from_attributes=True)


class PromotionListRead(BaseModel):
    """Lightweight list representation without nested objects."""
    id: int
    tenant_id: int
    name: str
    code: Optional[str]
    type: PromotionType
    status: PromotionStatus
    priority: int
    is_combinable: bool
    current_uses: int
    max_uses_total: Optional[int]
    valid_from: Optional[datetime]
    valid_to: Optional[datetime]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Engine / evaluation schemas
# ---------------------------------------------------------------------------


class OrderLineInput(BaseModel):
    product_id: int
    product_category_id: Optional[int] = None
    product_tags: List[str] = Field(default_factory=list)
    qty: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., gt=0)
    subtotal: Optional[Decimal] = None

    @model_validator(mode="after")
    def compute_subtotal(self) -> "OrderLineInput":
        if self.subtotal is None:
            self.subtotal = self.qty * self.unit_price
        return self


class EvaluateOrderRequest(BaseModel):
    customer_id: Optional[int] = None
    customer_type: str = Field(default="b2c", description="b2b or b2c")
    customer_segment: str = Field(default="regular", description="vip/regular/new/at_risk")
    customer_tags: List[str] = Field(default_factory=list)
    customer_region: str = ""
    customer_country: str = ""
    loyalty_points: int = 0
    is_first_order: bool = False
    order_date: Optional[datetime] = None
    order_channel: str = Field(default="online", description="online/phone/field/pos")
    payment_method: str = Field(default="credit_card")
    warehouse_id: Optional[int] = None
    order_lines: List[OrderLineInput] = Field(..., min_length=1)
    promo_code: Optional[str] = None

    @field_validator("promo_code")
    @classmethod
    def promo_code_uppercase(cls, v: Optional[str]) -> Optional[str]:
        return v.upper().strip() if v else v


class FreeProductResult(BaseModel):
    product_id: int
    qty: int


class DiscountResultSchema(BaseModel):
    promotion_id: int
    promotion_name: str
    discount_amount: Decimal
    discount_type: str
    description: str
    applied_to_lines: List[int] = []
    free_products: List[FreeProductResult] = []
    conditions_matched: List[str] = []


class EvaluateOrderResponse(BaseModel):
    applicable_promotions: List[DiscountResultSchema]
    total_discount: Decimal
    order_total_after_discount: Decimal
    free_products: List[FreeProductResult] = []


# ---------------------------------------------------------------------------
# Application (usage record)
# ---------------------------------------------------------------------------


class PromotionApplicationRead(BaseModel):
    id: int
    promotion_id: int
    order_id: Optional[int]
    customer_id: Optional[int]
    applied_at: datetime
    discount_amount: Decimal
    conditions_matched: Optional[Any]
    applied_by_rule: Optional[str]

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Analytics schemas
# ---------------------------------------------------------------------------


class PromotionAnalytics(BaseModel):
    promotion_id: int
    promotion_name: str
    total_uses: int
    total_discount_given: Decimal
    average_discount: Decimal
    unique_customers: int
    uses_by_day: List[Dict[str, Any]] = []


class SimulatePromotionRequest(BaseModel):
    promotion_id: int
    sample_orders: List[EvaluateOrderRequest]


class SimulatePromotionResponse(BaseModel):
    promotion_id: int
    promotion_name: str
    matched_orders: int
    total_orders: int
    match_rate: float
    total_discount_simulated: Decimal
    average_discount_per_matched_order: Decimal
    sample_results: List[EvaluateOrderResponse]


# ---------------------------------------------------------------------------
# Pagination / list
# ---------------------------------------------------------------------------


class PaginatedPromotions(BaseModel):
    items: List[PromotionListRead]
    total: int
    page: int
    page_size: int
    pages: int
