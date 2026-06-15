from dataclasses import dataclass, field
from decimal import Decimal
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
from .models import (
    Promotion,
    PromotionCondition,
    PromotionDiscount,
    ConditionType,
    ConditionOperator,
    DiscountType,
    DiscountScope,
    PromotionStatus,
)

logger = logging.getLogger(__name__)


@dataclass
class OrderLine:
    product_id: int
    product_category_id: Optional[int]
    product_tags: List[str]
    qty: Decimal
    unit_price: Decimal
    subtotal: Decimal


@dataclass
class OrderContext:
    tenant_id: int
    customer_id: Optional[int]
    customer_type: str          # b2b/b2c
    customer_segment: str       # vip/regular/new/at_risk
    customer_tags: List[str]
    customer_region: str
    customer_country: str
    loyalty_points: int
    is_first_order: bool
    order_date: datetime
    order_channel: str          # online/phone/field/pos
    payment_method: str
    warehouse_id: Optional[int]
    order_lines: List[OrderLine]
    order_total: Decimal
    order_qty_total: Decimal
    promo_code: Optional[str] = None


@dataclass
class DiscountResult:
    promotion_id: int
    promotion_name: str
    discount_amount: Decimal
    discount_type: str
    description: str
    applied_to_lines: List[int] = field(default_factory=list)   # line indices
    free_products: List[Dict] = field(default_factory=list)      # [{product_id, qty}]
    conditions_matched: List[str] = field(default_factory=list)


class PromotionEngine:
    """
    Sophisticated promotions rules engine supporting complex AND/OR condition combinations.

    Condition Logic:
    - Conditions with the same condition_group number are combined with AND
    - Conditions with different condition_group numbers are combined with OR
    - Example: group 0 has (region=LATAM AND type=B2B), group 1 has (min_order=500)
      This means: (region=LATAM AND type=B2B) OR (min_order > 500)
    """

    async def evaluate_order(
        self,
        promotions: List[Promotion],
        context: OrderContext,
    ) -> List[DiscountResult]:
        """Evaluate all active promotions against an order context."""
        results: List[DiscountResult] = []

        for promotion in sorted(promotions, key=lambda p: p.priority, reverse=True):
            if not self._is_promotion_valid(promotion, context):
                continue

            try:
                conditions_match = await self.evaluate_conditions(promotion.conditions, context)
                if conditions_match:
                    discount = await self.calculate_discount(promotion, context)
                    if discount and discount.discount_amount > Decimal("0"):
                        results.append(discount)
            except Exception as e:
                logger.error(f"Error evaluating promotion {promotion.id}: {e}", exc_info=True)
                continue

        return await self.resolve_conflicts(results, promotions)

    # ------------------------------------------------------------------
    # Validity checks
    # ------------------------------------------------------------------

    def _is_promotion_valid(self, promotion: Promotion, context: OrderContext) -> bool:
        """Check basic validity: status, dates, usage limits, code."""
        if promotion.status != PromotionStatus.ACTIVE:
            return False

        now = context.order_date
        if promotion.valid_from and now < promotion.valid_from:
            return False
        if promotion.valid_to and now > promotion.valid_to:
            return False

        if promotion.max_uses_total and promotion.current_uses >= promotion.max_uses_total:
            return False

        # If the promotion requires a code, the context must supply the exact code.
        if promotion.code and context.promo_code != promotion.code:
            return False

        return True

    # ------------------------------------------------------------------
    # Condition evaluation
    # ------------------------------------------------------------------

    async def evaluate_conditions(
        self,
        conditions: List[PromotionCondition],
        context: OrderContext,
    ) -> bool:
        """Evaluate condition groups with AND within groups, OR between groups."""
        if not conditions:
            return True

        groups: Dict[int, List[PromotionCondition]] = {}
        for cond in conditions:
            groups.setdefault(cond.condition_group, []).append(cond)

        # Any group passing means the overall result is True (OR between groups)
        for group_conditions in groups.values():
            group_result = True
            for condition in group_conditions:
                cond_result = await self.evaluate_single_condition(condition, context)
                if condition.negate:
                    cond_result = not cond_result
                if not cond_result:
                    group_result = False
                    break
            if group_result:
                return True

        return False

    async def evaluate_single_condition(
        self,
        condition: PromotionCondition,
        context: OrderContext,
    ) -> bool:
        """Dispatch to specific condition evaluator."""
        evaluators = {
            ConditionType.REGION: self._eval_region,
            ConditionType.CUSTOMER_SEGMENT: self._eval_customer_segment,
            ConditionType.CUSTOMER_TAG: self._eval_customer_tag,
            ConditionType.CUSTOMER_TYPE: self._eval_customer_type,
            ConditionType.PRODUCT: self._eval_product,
            ConditionType.PRODUCT_CATEGORY: self._eval_product_category,
            ConditionType.PRODUCT_TAG: self._eval_product_tag,
            ConditionType.MIN_ORDER_VALUE: self._eval_min_order_value,
            ConditionType.MIN_ORDER_QTY: self._eval_min_order_qty,
            ConditionType.MIN_PRODUCT_QTY: self._eval_min_product_qty,
            ConditionType.DATE_RANGE: self._eval_date_range,
            ConditionType.DAY_OF_WEEK: self._eval_day_of_week,
            ConditionType.TIME_OF_DAY: self._eval_time_of_day,
            ConditionType.PAYMENT_METHOD: self._eval_payment_method,
            ConditionType.CHANNEL: self._eval_channel,
            ConditionType.FIRST_ORDER: self._eval_first_order,
            ConditionType.LOYALTY_POINTS_MIN: self._eval_loyalty_points,
            ConditionType.WAREHOUSE: self._eval_warehouse,
            ConditionType.SALES_REP: self._eval_sales_rep,
        }
        evaluator = evaluators.get(condition.condition_type)
        if not evaluator:
            logger.warning(f"No evaluator for condition type {condition.condition_type}")
            return False
        return evaluator(condition, context)

    # ------------------------------------------------------------------
    # Individual condition evaluators
    # ------------------------------------------------------------------

    def _eval_region(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        val = cond.value
        if cond.operator == ConditionOperator.IN:
            regions = val if isinstance(val, list) else [val]
            return ctx.customer_country in regions or ctx.customer_region in regions
        elif cond.operator == ConditionOperator.NOT_IN:
            regions = val if isinstance(val, list) else [val]
            return ctx.customer_country not in regions and ctx.customer_region not in regions
        elif cond.operator == ConditionOperator.EQUALS:
            return ctx.customer_country == val or ctx.customer_region == val
        elif cond.operator == ConditionOperator.NOT_EQUALS:
            return ctx.customer_country != val and ctx.customer_region != val
        return False

    def _eval_customer_segment(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        val = cond.value
        if cond.operator == ConditionOperator.IN:
            segments = val if isinstance(val, list) else [val]
            return ctx.customer_segment in segments
        elif cond.operator == ConditionOperator.EQUALS:
            return ctx.customer_segment == val
        elif cond.operator == ConditionOperator.NOT_EQUALS:
            return ctx.customer_segment != val
        elif cond.operator == ConditionOperator.NOT_IN:
            segments = val if isinstance(val, list) else [val]
            return ctx.customer_segment not in segments
        return False

    def _eval_customer_tag(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        val = cond.value
        tags = val if isinstance(val, list) else [val]
        if cond.operator in (ConditionOperator.IN, ConditionOperator.CONTAINS):
            return any(t in ctx.customer_tags for t in tags)
        elif cond.operator == ConditionOperator.NOT_IN:
            return not any(t in ctx.customer_tags for t in tags)
        return False

    def _eval_customer_type(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        val = cond.value
        if cond.operator == ConditionOperator.EQUALS:
            return ctx.customer_type == val
        elif cond.operator == ConditionOperator.NOT_EQUALS:
            return ctx.customer_type != val
        elif cond.operator == ConditionOperator.IN:
            types = val if isinstance(val, list) else [val]
            return ctx.customer_type in types
        elif cond.operator == ConditionOperator.NOT_IN:
            types = val if isinstance(val, list) else [val]
            return ctx.customer_type not in types
        return False

    def _eval_product(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        product_ids = cond.value if isinstance(cond.value, list) else [cond.value]
        order_product_ids = [line.product_id for line in ctx.order_lines]
        if cond.operator in (ConditionOperator.IN, ConditionOperator.CONTAINS):
            return any(pid in order_product_ids for pid in product_ids)
        elif cond.operator == ConditionOperator.NOT_IN:
            return not any(pid in order_product_ids for pid in product_ids)
        elif cond.operator == ConditionOperator.EQUALS:
            return len(product_ids) == 1 and product_ids[0] in order_product_ids
        return False

    def _eval_product_category(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        cat_ids = cond.value if isinstance(cond.value, list) else [cond.value]
        order_cat_ids = [line.product_category_id for line in ctx.order_lines if line.product_category_id]
        if cond.operator in (ConditionOperator.IN, ConditionOperator.CONTAINS):
            return any(cid in order_cat_ids for cid in cat_ids)
        elif cond.operator == ConditionOperator.NOT_IN:
            return not any(cid in order_cat_ids for cid in cat_ids)
        return False

    def _eval_product_tag(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        tags = cond.value if isinstance(cond.value, list) else [cond.value]
        order_tags: set = set()
        for line in ctx.order_lines:
            order_tags.update(line.product_tags)
        if cond.operator in (ConditionOperator.IN, ConditionOperator.CONTAINS):
            return any(t in order_tags for t in tags)
        elif cond.operator == ConditionOperator.NOT_IN:
            return not any(t in order_tags for t in tags)
        return False

    def _eval_min_order_value(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        threshold = Decimal(str(cond.value))
        if cond.operator == ConditionOperator.GREATER_THAN:
            return ctx.order_total > threshold
        elif cond.operator == ConditionOperator.LESS_THAN:
            return ctx.order_total < threshold
        elif cond.operator == ConditionOperator.EQUALS:
            return ctx.order_total == threshold
        # Default: treat as >= (minimum order value)
        return ctx.order_total >= threshold

    def _eval_min_order_qty(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        threshold = Decimal(str(cond.value))
        if cond.operator == ConditionOperator.GREATER_THAN:
            return ctx.order_qty_total > threshold
        elif cond.operator == ConditionOperator.LESS_THAN:
            return ctx.order_qty_total < threshold
        return ctx.order_qty_total >= threshold

    def _eval_min_product_qty(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        val = cond.value
        if isinstance(val, dict):
            product_id = val.get("product_id")
            min_qty = Decimal(str(val.get("min_qty", 1)))
            if product_id:
                for line in ctx.order_lines:
                    if line.product_id == product_id and line.qty >= min_qty:
                        return True
                return False
            # No specific product — check total qty
            return ctx.order_qty_total >= min_qty
        return ctx.order_qty_total >= Decimal(str(val))

    def _eval_date_range(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        val = cond.value
        if isinstance(val, dict):
            from_date = datetime.fromisoformat(val["from"]) if val.get("from") else None
            to_date = datetime.fromisoformat(val["to"]) if val.get("to") else None
            if from_date and ctx.order_date < from_date:
                return False
            if to_date and ctx.order_date > to_date:
                return False
        return True

    def _eval_day_of_week(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        # value: list of day numbers (0=Monday, 6=Sunday)
        days = cond.value if isinstance(cond.value, list) else [cond.value]
        return ctx.order_date.weekday() in days

    def _eval_time_of_day(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        # value: {from: "14:00", to: "18:00"}
        val = cond.value
        if isinstance(val, dict):
            from_parts = val.get("from", "00:00").split(":")
            to_parts = val.get("to", "23:59").split(":")
            from_minutes = int(from_parts[0]) * 60 + int(from_parts[1])
            to_minutes = int(to_parts[0]) * 60 + int(to_parts[1])
            current_minutes = ctx.order_date.hour * 60 + ctx.order_date.minute
            return from_minutes <= current_minutes <= to_minutes
        return True

    def _eval_payment_method(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        val = cond.value
        methods = val if isinstance(val, list) else [val]
        if cond.operator in (ConditionOperator.IN, ConditionOperator.EQUALS):
            return ctx.payment_method in methods
        elif cond.operator in (ConditionOperator.NOT_IN, ConditionOperator.NOT_EQUALS):
            return ctx.payment_method not in methods
        return False

    def _eval_channel(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        channels = cond.value if isinstance(cond.value, list) else [cond.value]
        if cond.operator in (ConditionOperator.IN, ConditionOperator.EQUALS):
            return ctx.order_channel in channels
        elif cond.operator in (ConditionOperator.NOT_IN, ConditionOperator.NOT_EQUALS):
            return ctx.order_channel not in channels
        return False

    def _eval_first_order(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        if isinstance(cond.value, bool):
            expected = cond.value
        else:
            expected = str(cond.value).lower() in ("true", "1", "yes")
        return ctx.is_first_order == expected

    def _eval_loyalty_points(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        threshold = int(cond.value)
        if cond.operator == ConditionOperator.GREATER_THAN:
            return ctx.loyalty_points > threshold
        elif cond.operator == ConditionOperator.LESS_THAN:
            return ctx.loyalty_points < threshold
        return ctx.loyalty_points >= threshold

    def _eval_warehouse(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        warehouses = cond.value if isinstance(cond.value, list) else [cond.value]
        if cond.operator in (ConditionOperator.IN, ConditionOperator.EQUALS):
            return ctx.warehouse_id in warehouses
        elif cond.operator in (ConditionOperator.NOT_IN, ConditionOperator.NOT_EQUALS):
            return ctx.warehouse_id not in warehouses
        return False

    def _eval_sales_rep(self, cond: PromotionCondition, ctx: OrderContext) -> bool:
        # Sales rep evaluation is handled at the service layer where rep context is available.
        return True

    # ------------------------------------------------------------------
    # Discount calculation
    # ------------------------------------------------------------------

    async def calculate_discount(
        self,
        promotion: Promotion,
        context: OrderContext,
    ) -> Optional[DiscountResult]:
        """Calculate the actual discount based on the promotion's discount rules."""
        if not promotion.discounts:
            return None

        discount_config = promotion.discounts[0]  # primary discount rule
        total_discount = Decimal("0")
        applied_lines: List[int] = []
        free_products: List[Dict] = []
        description_parts: List[str] = []

        if discount_config.discount_type == DiscountType.PERCENTAGE:
            base = self._get_applicable_base(discount_config, context, applied_lines)
            pct = Decimal(str(discount_config.discount_value)) / 100
            total_discount = base * pct
            if discount_config.max_discount_amount:
                total_discount = min(total_discount, Decimal(str(discount_config.max_discount_amount)))
            description_parts.append(f"{discount_config.discount_value}% off")

        elif discount_config.discount_type == DiscountType.FIXED_AMOUNT:
            raw = Decimal(str(discount_config.discount_value))
            total_discount = min(raw, context.order_total)
            description_parts.append(f"{discount_config.discount_value} off")

        elif discount_config.discount_type == DiscountType.BUY_X_GET_Y:
            result = self._calculate_buy_x_get_y(discount_config, context)
            total_discount = result["discount"]
            free_products = result["free_products"]
            description_parts.append(
                f"Buy {discount_config.buy_quantity} Get {discount_config.get_quantity}"
            )

        elif discount_config.discount_type == DiscountType.TIERED:
            total_discount = self._calculate_tiered(discount_config, context)
            description_parts.append("Tiered discount applied")

        elif discount_config.discount_type == DiscountType.FREE_PRODUCT:
            free_products = [
                {
                    "product_id": discount_config.free_product_id,
                    "qty": discount_config.free_quantity or 1,
                }
            ]
            description_parts.append("Free product included")

        elif discount_config.discount_type == DiscountType.FIXED_PRICE:
            base = self._get_applicable_base(discount_config, context, applied_lines)
            fixed = Decimal(str(discount_config.discount_value))
            total_discount = max(Decimal("0"), base - fixed)
            description_parts.append("Fixed price applied")

        return DiscountResult(
            promotion_id=promotion.id,
            promotion_name=promotion.name,
            discount_amount=total_discount.quantize(Decimal("0.01")),
            discount_type=discount_config.discount_type.value,
            description=" - ".join(description_parts) if description_parts else promotion.name,
            applied_to_lines=applied_lines,
            free_products=free_products,
        )

    def _get_applicable_base(
        self,
        discount: PromotionDiscount,
        ctx: OrderContext,
        applied_lines: List[int],
    ) -> Decimal:
        if discount.applies_to == DiscountScope.ORDER:
            return ctx.order_total

        elif discount.applies_to == DiscountScope.SPECIFIC_PRODUCTS:
            product_ids = set(discount.applies_to_product_ids or [])
            total = Decimal("0")
            for i, line in enumerate(ctx.order_lines):
                if line.product_id in product_ids:
                    total += line.subtotal
                    applied_lines.append(i)
            return total

        elif discount.applies_to == DiscountScope.SPECIFIC_CATEGORIES:
            cat_ids = set(discount.applies_to_category_ids or [])
            total = Decimal("0")
            for i, line in enumerate(ctx.order_lines):
                if line.product_category_id in cat_ids:
                    total += line.subtotal
                    applied_lines.append(i)
            return total

        elif discount.applies_to == DiscountScope.CHEAPEST_ITEM:
            if ctx.order_lines:
                cheapest = min(ctx.order_lines, key=lambda l: l.unit_price)
                applied_lines.append(ctx.order_lines.index(cheapest))
                return cheapest.unit_price
            return Decimal("0")

        elif discount.applies_to == DiscountScope.MOST_EXPENSIVE_ITEM:
            if ctx.order_lines:
                priciest = max(ctx.order_lines, key=lambda l: l.unit_price)
                applied_lines.append(ctx.order_lines.index(priciest))
                return priciest.unit_price
            return Decimal("0")

        return ctx.order_total

    def _calculate_buy_x_get_y(self, discount: PromotionDiscount, ctx: OrderContext) -> Dict:
        buy_qty = discount.buy_quantity or 1
        get_qty = discount.get_quantity or 1
        get_pct = Decimal(str(discount.get_discount_percent or 100)) / 100

        total_qty = int(ctx.order_qty_total)
        sets = total_qty // (buy_qty + get_qty)

        if sets == 0:
            return {"discount": Decimal("0"), "free_products": []}

        free_products: List[Dict] = []
        if discount.get_product_id:
            free_products = [
                {"product_id": discount.get_product_id, "qty": sets * get_qty}
            ]
            discount_amount = Decimal("0")
        else:
            # Discount on Y cheapest items
            sorted_lines = sorted(ctx.order_lines, key=lambda l: l.unit_price)
            discount_amount = Decimal("0")
            remaining_free = sets * get_qty
            for line in sorted_lines:
                if remaining_free <= 0:
                    break
                qty_to_discount = min(int(line.qty), remaining_free)
                discount_amount += line.unit_price * qty_to_discount * get_pct
                remaining_free -= qty_to_discount

        return {"discount": discount_amount, "free_products": free_products}

    def _calculate_tiered(self, discount: PromotionDiscount, ctx: OrderContext) -> Decimal:
        tiers = discount.tiers or []
        if not tiers:
            return Decimal("0")

        applicable_tier = None
        for tier in sorted(tiers, key=lambda t: t.get("min_qty", 0), reverse=True):
            if ctx.order_qty_total >= Decimal(str(tier.get("min_qty", 0))):
                applicable_tier = tier
                break

        if not applicable_tier:
            return Decimal("0")

        # Tiers can specify either a percentage or a fixed amount
        if "discount_pct" in applicable_tier:
            pct = Decimal(str(applicable_tier["discount_pct"])) / 100
            return ctx.order_total * pct
        elif "discount" in applicable_tier:
            pct = Decimal(str(applicable_tier["discount"])) / 100
            return ctx.order_total * pct
        elif "discount_amount" in applicable_tier:
            return min(Decimal(str(applicable_tier["discount_amount"])), ctx.order_total)

        return Decimal("0")

    # ------------------------------------------------------------------
    # Conflict resolution
    # ------------------------------------------------------------------

    async def resolve_conflicts(
        self,
        results: List[DiscountResult],
        promotions: List[Promotion],
    ) -> List[DiscountResult]:
        """
        Resolve conflicts between promotions.
        - Combinable promotions are all kept.
        - Among non-combinable promotions only the one with the highest discount wins.
        """
        if len(results) <= 1:
            return results

        promo_map: Dict[int, Promotion] = {p.id: p for p in promotions}

        combinable = [r for r in results if promo_map.get(r.promotion_id) and promo_map[r.promotion_id].is_combinable]
        non_combinable = [r for r in results if not (promo_map.get(r.promotion_id) and promo_map[r.promotion_id].is_combinable)]

        final = list(combinable)

        if non_combinable:
            best = max(non_combinable, key=lambda r: r.discount_amount)
            final.append(best)

        return sorted(final, key=lambda r: r.discount_amount, reverse=True)
