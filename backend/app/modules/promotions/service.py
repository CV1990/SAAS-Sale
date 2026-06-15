"""
Promotions service layer.

Handles all business operations for the promotions module including CRUD,
order evaluation, simulation, and analytics.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .engine import DiscountResult, OrderContext, OrderLine, PromotionEngine
from .models import (
    DiscountScope,
    Promotion,
    PromotionApplication,
    PromotionCondition,
    PromotionDiscount,
    PromotionRegion,
    PromotionStatus,
)
from .schemas import (
    DiscountResultSchema,
    EvaluateOrderRequest,
    EvaluateOrderResponse,
    FreeProductResult,
    PaginatedPromotions,
    PromotionAnalytics,
    PromotionCreate,
    PromotionRead,
    PromotionUpdate,
    SimulatePromotionRequest,
    SimulatePromotionResponse,
)

_engine = PromotionEngine()


class PromotionService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    async def create_promotion(
        self,
        tenant_id: int,
        data: PromotionCreate,
        created_by: Optional[int] = None,
    ) -> Promotion:
        """Create a new promotion with all nested objects."""
        promo = Promotion(
            tenant_id=tenant_id,
            name=data.name,
            description=data.description,
            code=data.code,
            type=data.type,
            status=data.status,
            priority=data.priority,
            is_combinable=data.is_combinable,
            max_uses_total=data.max_uses_total,
            max_uses_per_customer=data.max_uses_per_customer,
            valid_from=data.valid_from,
            valid_to=data.valid_to,
            created_by=created_by,
        )
        self.db.add(promo)
        await self.db.flush()  # get promo.id

        for c in data.conditions:
            self.db.add(PromotionCondition(
                promotion_id=promo.id,
                condition_group=c.condition_group,
                condition_type=c.condition_type,
                operator=c.operator,
                value=c.value,
                negate=c.negate,
            ))

        for d in data.discounts:
            tiers_data = None
            if d.tiers:
                tiers_data = [t.model_dump() for t in d.tiers]
            self.db.add(PromotionDiscount(
                promotion_id=promo.id,
                discount_type=d.discount_type,
                discount_value=d.discount_value,
                max_discount_amount=d.max_discount_amount,
                buy_quantity=d.buy_quantity,
                get_quantity=d.get_quantity,
                get_product_id=d.get_product_id,
                get_discount_percent=d.get_discount_percent,
                free_product_id=d.free_product_id,
                free_quantity=d.free_quantity,
                tiers=tiers_data,
                applies_to=d.applies_to,
                applies_to_product_ids=d.applies_to_product_ids,
                applies_to_category_ids=d.applies_to_category_ids,
            ))

        for r in data.regions:
            self.db.add(PromotionRegion(
                promotion_id=promo.id,
                region_type=r.region_type,
                region_code=r.region_code,
                region_name=r.region_name,
            ))

        await self.db.commit()
        await self.db.refresh(promo)
        return await self._get_promotion_with_relations(promo.id)

    async def get_promotion(self, promotion_id: int, tenant_id: int) -> Optional[Promotion]:
        return await self._get_promotion_with_relations(promotion_id, tenant_id)

    async def list_promotions(
        self,
        tenant_id: int,
        status: Optional[PromotionStatus] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedPromotions:
        from .schemas import PromotionListRead

        base_q = select(Promotion).where(Promotion.tenant_id == tenant_id)
        if status:
            base_q = base_q.where(Promotion.status == status)

        count_q = select(func.count()).select_from(base_q.subquery())
        total_result = await self.db.execute(count_q)
        total = total_result.scalar_one()

        offset = (page - 1) * page_size
        items_q = base_q.order_by(Promotion.priority.desc(), Promotion.created_at.desc()).offset(offset).limit(page_size)
        result = await self.db.execute(items_q)
        items = result.scalars().all()

        return PaginatedPromotions(
            items=[PromotionListRead.model_validate(p) for p in items],
            total=total,
            page=page,
            page_size=page_size,
            pages=math.ceil(total / page_size) if total else 0,
        )

    async def update_promotion(
        self,
        promotion_id: int,
        tenant_id: int,
        data: PromotionUpdate,
    ) -> Optional[Promotion]:
        promo = await self._get_promotion_with_relations(promotion_id, tenant_id)
        if not promo:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(promo, field, value)

        await self.db.commit()
        await self.db.refresh(promo)
        return await self._get_promotion_with_relations(promotion_id, tenant_id)

    async def delete_promotion(self, promotion_id: int, tenant_id: int) -> bool:
        promo = await self._get_promotion_with_relations(promotion_id, tenant_id)
        if not promo:
            return False
        await self.db.delete(promo)
        await self.db.commit()
        return True

    async def activate_promotion(self, promotion_id: int, tenant_id: int) -> Optional[Promotion]:
        return await self.update_promotion(
            promotion_id, tenant_id, PromotionUpdate(status=PromotionStatus.ACTIVE)
        )

    async def pause_promotion(self, promotion_id: int, tenant_id: int) -> Optional[Promotion]:
        return await self.update_promotion(
            promotion_id, tenant_id, PromotionUpdate(status=PromotionStatus.PAUSED)
        )

    async def cancel_promotion(self, promotion_id: int, tenant_id: int) -> Optional[Promotion]:
        return await self.update_promotion(
            promotion_id, tenant_id, PromotionUpdate(status=PromotionStatus.CANCELLED)
        )

    # ------------------------------------------------------------------
    # Engine integration
    # ------------------------------------------------------------------

    async def evaluate_order(
        self,
        tenant_id: int,
        request: EvaluateOrderRequest,
    ) -> EvaluateOrderResponse:
        """Run all active promotions against an incoming order and return applicable discounts."""
        promotions = await self._get_active_promotions(tenant_id)
        context = self._build_context(tenant_id, request)
        results = await _engine.evaluate_order(promotions, context)

        total_discount = sum(r.discount_amount for r in results)
        order_total = context.order_total

        all_free_products: List[FreeProductResult] = []
        for r in results:
            for fp in r.free_products:
                all_free_products.append(FreeProductResult(**fp))

        return EvaluateOrderResponse(
            applicable_promotions=[self._result_to_schema(r) for r in results],
            total_discount=total_discount.quantize(Decimal("0.01")),
            order_total_after_discount=max(Decimal("0"), order_total - total_discount).quantize(Decimal("0.01")),
            free_products=all_free_products,
        )

    async def apply_promotions_to_order(
        self,
        tenant_id: int,
        order_id: int,
        customer_id: Optional[int],
        request: EvaluateOrderRequest,
    ) -> EvaluateOrderResponse:
        """Evaluate and record promotion applications for a confirmed order."""
        response = await self.evaluate_order(tenant_id, request)
        now = datetime.now(timezone.utc)

        for result in response.applicable_promotions:
            # Record the application
            self.db.add(PromotionApplication(
                promotion_id=result.promotion_id,
                order_id=order_id,
                customer_id=customer_id,
                applied_at=now,
                discount_amount=result.discount_amount,
                conditions_matched=result.conditions_matched,
                applied_by_rule=result.description,
            ))
            # Increment usage counter
            await self.db.execute(
                update(Promotion)
                .where(Promotion.id == result.promotion_id)
                .values(current_uses=Promotion.current_uses + 1)
            )

        await self.db.commit()
        return response

    async def simulate_promotion(
        self,
        tenant_id: int,
        request: SimulatePromotionRequest,
    ) -> SimulatePromotionResponse:
        """Simulate a specific promotion against a batch of sample orders."""
        promo = await self._get_promotion_with_relations(request.promotion_id, tenant_id)
        if not promo:
            raise ValueError(f"Promotion {request.promotion_id} not found")

        matched = 0
        total_discount = Decimal("0")
        sample_results: List[EvaluateOrderResponse] = []

        for order_req in request.sample_orders:
            context = self._build_context(tenant_id, order_req)
            results = await _engine.evaluate_order([promo], context)
            order_total = context.order_total

            all_free: List[FreeProductResult] = []
            for r in results:
                for fp in r.free_products:
                    all_free.append(FreeProductResult(**fp))

            disc_sum = sum(r.discount_amount for r in results)
            resp = EvaluateOrderResponse(
                applicable_promotions=[self._result_to_schema(r) for r in results],
                total_discount=disc_sum.quantize(Decimal("0.01")),
                order_total_after_discount=max(Decimal("0"), order_total - disc_sum).quantize(Decimal("0.01")),
                free_products=all_free,
            )
            sample_results.append(resp)

            if results:
                matched += 1
                total_discount += disc_sum

        total_orders = len(request.sample_orders)
        match_rate = (matched / total_orders) if total_orders else 0.0
        avg_discount = (total_discount / matched).quantize(Decimal("0.01")) if matched else Decimal("0")

        return SimulatePromotionResponse(
            promotion_id=promo.id,
            promotion_name=promo.name,
            matched_orders=matched,
            total_orders=total_orders,
            match_rate=round(match_rate, 4),
            total_discount_simulated=total_discount.quantize(Decimal("0.01")),
            average_discount_per_matched_order=avg_discount,
            sample_results=sample_results,
        )

    # ------------------------------------------------------------------
    # Analytics
    # ------------------------------------------------------------------

    async def get_promotion_analytics(
        self,
        promotion_id: int,
        tenant_id: int,
    ) -> Optional[PromotionAnalytics]:
        promo = await self._get_promotion_with_relations(promotion_id, tenant_id)
        if not promo:
            return None

        apps_q = select(PromotionApplication).where(
            PromotionApplication.promotion_id == promotion_id
        )
        apps_result = await self.db.execute(apps_q)
        apps = apps_result.scalars().all()

        if not apps:
            return PromotionAnalytics(
                promotion_id=promotion_id,
                promotion_name=promo.name,
                total_uses=0,
                total_discount_given=Decimal("0"),
                average_discount=Decimal("0"),
                unique_customers=0,
                uses_by_day=[],
            )

        total_discount = sum(Decimal(str(a.discount_amount)) for a in apps)
        unique_customers = len({a.customer_id for a in apps if a.customer_id})

        # Group by day
        by_day: Dict[str, Dict] = {}
        for a in apps:
            day_key = a.applied_at.date().isoformat()
            if day_key not in by_day:
                by_day[day_key] = {"date": day_key, "uses": 0, "discount": Decimal("0")}
            by_day[day_key]["uses"] += 1
            by_day[day_key]["discount"] += Decimal(str(a.discount_amount))

        uses_by_day = [
            {
                "date": v["date"],
                "uses": v["uses"],
                "discount": float(v["discount"]),
            }
            for v in sorted(by_day.values(), key=lambda x: x["date"])
        ]

        return PromotionAnalytics(
            promotion_id=promotion_id,
            promotion_name=promo.name,
            total_uses=len(apps),
            total_discount_given=total_discount.quantize(Decimal("0.01")),
            average_discount=(total_discount / len(apps)).quantize(Decimal("0.01")),
            unique_customers=unique_customers,
            uses_by_day=uses_by_day,
        )

    async def expire_old_promotions(self) -> int:
        """Mark promotions past their valid_to date as EXPIRED. Called by Celery beat."""
        now = datetime.now(timezone.utc)
        result = await self.db.execute(
            update(Promotion)
            .where(
                Promotion.valid_to < now,
                Promotion.status == PromotionStatus.ACTIVE,
            )
            .values(status=PromotionStatus.EXPIRED)
        )
        await self.db.commit()
        return result.rowcount  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _get_promotion_with_relations(
        self,
        promotion_id: int,
        tenant_id: Optional[int] = None,
    ) -> Optional[Promotion]:
        q = (
            select(Promotion)
            .options(
                selectinload(Promotion.conditions),
                selectinload(Promotion.discounts),
                selectinload(Promotion.regions),
            )
            .where(Promotion.id == promotion_id)
        )
        if tenant_id is not None:
            q = q.where(Promotion.tenant_id == tenant_id)
        result = await self.db.execute(q)
        return result.scalar_one_or_none()

    async def _get_active_promotions(self, tenant_id: int) -> List[Promotion]:
        q = (
            select(Promotion)
            .options(
                selectinload(Promotion.conditions),
                selectinload(Promotion.discounts),
                selectinload(Promotion.regions),
            )
            .where(
                Promotion.tenant_id == tenant_id,
                Promotion.status == PromotionStatus.ACTIVE,
            )
            .order_by(Promotion.priority.desc())
        )
        result = await self.db.execute(q)
        return list(result.scalars().all())

    def _build_context(self, tenant_id: int, req: EvaluateOrderRequest) -> OrderContext:
        lines = [
            OrderLine(
                product_id=line.product_id,
                product_category_id=line.product_category_id,
                product_tags=line.product_tags,
                qty=line.qty,
                unit_price=line.unit_price,
                subtotal=line.subtotal or (line.qty * line.unit_price),
            )
            for line in req.order_lines
        ]
        order_total = sum(l.subtotal for l in lines)
        order_qty_total = sum(l.qty for l in lines)

        return OrderContext(
            tenant_id=tenant_id,
            customer_id=req.customer_id,
            customer_type=req.customer_type,
            customer_segment=req.customer_segment,
            customer_tags=req.customer_tags,
            customer_region=req.customer_region,
            customer_country=req.customer_country,
            loyalty_points=req.loyalty_points,
            is_first_order=req.is_first_order,
            order_date=req.order_date or datetime.now(timezone.utc),
            order_channel=req.order_channel,
            payment_method=req.payment_method,
            warehouse_id=req.warehouse_id,
            order_lines=lines,
            order_total=order_total,
            order_qty_total=order_qty_total,
            promo_code=req.promo_code,
        )

    @staticmethod
    def _result_to_schema(r: DiscountResult) -> DiscountResultSchema:
        return DiscountResultSchema(
            promotion_id=r.promotion_id,
            promotion_name=r.promotion_name,
            discount_amount=r.discount_amount,
            discount_type=r.discount_type,
            description=r.description,
            applied_to_lines=r.applied_to_lines,
            free_products=[FreeProductResult(**fp) for fp in r.free_products],
            conditions_matched=r.conditions_matched,
        )
