from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, extract
from fastapi import HTTPException, status
from app.modules.sales.models import (
    Customer, PriceList, PriceListItem, SalesOrder, SalesOrderLine, Shipment,
    OrderState, ShipmentStatus, CustomerSegment
)
from app.modules.sales.schemas import (
    CustomerCreate, CustomerUpdate, CustomerFilter,
    PriceListCreate, PriceListUpdate,
    SalesOrderCreate, SalesOrderUpdate, SalesOrderFilter,
    ShipOrderRequest,
    DashboardStats, MonthlyRevenue, RegionSales, PriceCalculation,
)


class SalesService:
    # ── Customers ─────────────────────────────────────────────────────────────

    async def get_customers(
        self, db: AsyncSession, tenant_id: int,
        filters: Optional[CustomerFilter] = None,
        skip: int = 0, limit: int = 100
    ) -> Tuple[int, List[Customer]]:
        query = select(Customer).where(Customer.tenant_id == tenant_id)
        if filters:
            if filters.segment:
                query = query.where(Customer.segment == filters.segment)
            if filters.region:
                query = query.where(Customer.region == filters.region)
            if filters.assigned_to:
                query = query.where(Customer.assigned_to == filters.assigned_to)
            if filters.search:
                term = f"%{filters.search}%"
                query = query.where(or_(
                    Customer.name.ilike(term),
                    Customer.email.ilike(term),
                ))
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Customer.name))
        return count, list(result.scalars().all())

    async def get_customer(self, db: AsyncSession, customer_id: int, tenant_id: int) -> Customer:
        result = await db.execute(select(Customer).where(Customer.id == customer_id, Customer.tenant_id == tenant_id))
        cust = result.scalar_one_or_none()
        if not cust:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
        return cust

    async def create_customer(self, db: AsyncSession, tenant_id: int, data: CustomerCreate) -> Customer:
        cust = Customer(tenant_id=tenant_id, **data.model_dump())
        db.add(cust)
        await db.flush()
        await db.refresh(cust)
        return cust

    async def update_customer(self, db: AsyncSession, customer_id: int, tenant_id: int, data: CustomerUpdate) -> Customer:
        cust = await self.get_customer(db, customer_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(cust, field, value)
        db.add(cust)
        await db.flush()
        await db.refresh(cust)
        return cust

    async def delete_customer(self, db: AsyncSession, customer_id: int, tenant_id: int) -> None:
        cust = await self.get_customer(db, customer_id, tenant_id)
        cust.is_active = False
        db.add(cust)
        await db.flush()

    # ── Price Lists ───────────────────────────────────────────────────────────

    async def get_price_lists(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[PriceList]]:
        query = select(PriceList).where(PriceList.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_price_list(self, db: AsyncSession, pl_id: int, tenant_id: int) -> PriceList:
        result = await db.execute(select(PriceList).where(PriceList.id == pl_id, PriceList.tenant_id == tenant_id))
        pl = result.scalar_one_or_none()
        if not pl:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Price list not found")
        return pl

    async def create_price_list(self, db: AsyncSession, tenant_id: int, data: PriceListCreate) -> PriceList:
        items_data = data.model_dump(exclude={"items"})
        pl = PriceList(tenant_id=tenant_id, **items_data)
        if data.items:
            for item_data in data.items:
                item = PriceListItem(**item_data.model_dump())
                pl.items.append(item)
        db.add(pl)
        await db.flush()
        await db.refresh(pl)
        return pl

    async def update_price_list(self, db: AsyncSession, pl_id: int, tenant_id: int, data: PriceListUpdate) -> PriceList:
        pl = await self.get_price_list(db, pl_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(pl, field, value)
        db.add(pl)
        await db.flush()
        await db.refresh(pl)
        return pl

    async def delete_price_list(self, db: AsyncSession, pl_id: int, tenant_id: int) -> None:
        pl = await self.get_price_list(db, pl_id, tenant_id)
        pl.is_active = False
        db.add(pl)
        await db.flush()

    async def apply_price_list(self, db: AsyncSession, customer_id: int, product_id: int, qty: Decimal, tenant_id: int) -> PriceCalculation:
        cust = await self.get_customer(db, customer_id, tenant_id)
        # Get base product price
        from app.modules.inventory.models import Product
        result = await db.execute(select(Product).where(Product.id == product_id, Product.tenant_id == tenant_id))
        product = result.scalar_one_or_none()
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

        base_price = Decimal(str(product.sale_price or 0))
        discount_percent = Decimal("0")
        price_list_name = None

        if cust.price_list_id:
            pl_result = await db.execute(
                select(PriceListItem).where(
                    PriceListItem.price_list_id == cust.price_list_id,
                    PriceListItem.product_id == product_id,
                    PriceListItem.min_qty <= qty,
                )
                .order_by(PriceListItem.min_qty.desc())
                .limit(1)
            )
            item = pl_result.scalar_one_or_none()
            if item:
                if item.price:
                    base_price = Decimal(str(item.price))
                discount_percent = Decimal(str(item.discount_percent or 0))
                pl_result2 = await db.execute(select(PriceList).where(PriceList.id == cust.price_list_id))
                pl = pl_result2.scalar_one_or_none()
                if pl:
                    price_list_name = pl.name

        final_price = base_price * (1 - discount_percent / 100)
        return PriceCalculation(
            product_id=product_id,
            customer_id=customer_id,
            quantity=qty,
            base_price=base_price,
            discount_percent=discount_percent,
            final_price=final_price,
            price_list_name=price_list_name,
        )

    # ── Sales Orders ──────────────────────────────────────────────────────────

    def _generate_so_number(self, tenant_id: int, count: int) -> str:
        return f"SO-{tenant_id:04d}-{count + 1:06d}"

    def _compute_so_totals(self, order: SalesOrder) -> None:
        subtotal = Decimal("0")
        discount_total = Decimal("0")
        tax_amount = Decimal("0")
        for line in order.lines:
            qty = Decimal(str(line.quantity))
            price = Decimal(str(line.unit_price))
            disc_pct = Decimal(str(line.discount_percent)) / 100
            tax_rate = Decimal(str(line.tax_rate)) / 100
            line_subtotal = qty * price
            line_discount = line_subtotal * disc_pct
            line_after_disc = line_subtotal - line_discount
            line_tax = line_after_disc * tax_rate
            line.subtotal = line_after_disc + line_tax
            subtotal += line_subtotal
            discount_total += line_discount
            tax_amount += line_tax
        order.subtotal = subtotal
        order.discount_amount = discount_total
        order.tax_amount = tax_amount
        order.total = subtotal - discount_total + tax_amount

    async def get_orders(
        self, db: AsyncSession, tenant_id: int,
        filters: Optional[SalesOrderFilter] = None,
        skip: int = 0, limit: int = 50
    ) -> Tuple[int, List[SalesOrder]]:
        query = select(SalesOrder).where(SalesOrder.tenant_id == tenant_id)
        if filters:
            if filters.state:
                query = query.where(SalesOrder.state == filters.state)
            if filters.region:
                query = query.where(SalesOrder.region == filters.region)
            if filters.customer_id:
                query = query.where(SalesOrder.customer_id == filters.customer_id)
            if filters.date_from:
                query = query.where(SalesOrder.date >= filters.date_from)
            if filters.date_to:
                query = query.where(SalesOrder.date <= filters.date_to)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(SalesOrder.created_at.desc()))
        return count, list(result.scalars().all())

    async def get_order(self, db: AsyncSession, order_id: int, tenant_id: int) -> SalesOrder:
        result = await db.execute(select(SalesOrder).where(SalesOrder.id == order_id, SalesOrder.tenant_id == tenant_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sales order not found")
        return order

    async def create_order(self, db: AsyncSession, tenant_id: int, data: SalesOrderCreate) -> SalesOrder:
        count = (await db.execute(select(func.count(SalesOrder.id)).where(SalesOrder.tenant_id == tenant_id))).scalar_one()
        number = self._generate_so_number(tenant_id, count)
        lines_data = data.model_dump(exclude={"lines"})
        order = SalesOrder(tenant_id=tenant_id, number=number, **lines_data)
        for line_data in data.lines:
            line = SalesOrderLine(**line_data.model_dump())
            order.lines.append(line)
        self._compute_so_totals(order)
        db.add(order)
        await db.flush()
        await db.refresh(order)
        return order

    async def update_order(self, db: AsyncSession, order_id: int, tenant_id: int, data: SalesOrderUpdate) -> SalesOrder:
        order = await self.get_order(db, order_id, tenant_id)
        if order.state not in (OrderState.DRAFT,):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft orders can be edited")
        update_data = data.model_dump(exclude_unset=True, exclude={"lines"})
        for field, value in update_data.items():
            setattr(order, field, value)
        if data.lines is not None:
            for line in order.lines:
                await db.delete(line)
            order.lines = []
            for line_data in data.lines:
                line = SalesOrderLine(**line_data.model_dump())
                order.lines.append(line)
            self._compute_so_totals(order)
        db.add(order)
        await db.flush()
        await db.refresh(order)
        return order

    async def confirm_order(self, db: AsyncSession, order_id: int, tenant_id: int) -> SalesOrder:
        order = await self.get_order(db, order_id, tenant_id)
        if order.state != OrderState.DRAFT:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft orders can be confirmed")
        order.state = OrderState.CONFIRMED
        db.add(order)
        await db.flush()
        await db.refresh(order)
        return order

    async def delete_order(self, db: AsyncSession, order_id: int, tenant_id: int) -> None:
        order = await self.get_order(db, order_id, tenant_id)
        if order.state not in (OrderState.DRAFT,):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft orders can be deleted")
        order.is_active = False
        order.state = OrderState.CANCELLED
        db.add(order)
        await db.flush()

    async def ship_order(self, db: AsyncSession, order_id: int, tenant_id: int, data: ShipOrderRequest) -> Shipment:
        order = await self.get_order(db, order_id, tenant_id)
        if order.state not in (OrderState.CONFIRMED, OrderState.PICKING):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order must be confirmed before shipping")
        shipment = Shipment(
            tenant_id=tenant_id,
            order_id=order_id,
            ship_date=data.ship_date,
            tracking_number=data.tracking_number,
            carrier=data.carrier,
            status=ShipmentStatus.in_transit,
            estimated_delivery=data.estimated_delivery,
            shipping_address=data.shipping_address,
            notes=data.notes,
        )
        db.add(shipment)
        order.state = OrderState.SHIPPED
        db.add(order)
        await db.flush()
        await db.refresh(shipment)
        return shipment

    # ── Shipments ─────────────────────────────────────────────────────────────

    async def get_shipments(self, db: AsyncSession, tenant_id: int, order_id: Optional[int] = None, skip: int = 0, limit: int = 50) -> Tuple[int, List[Shipment]]:
        query = select(Shipment).where(Shipment.tenant_id == tenant_id)
        if order_id:
            query = query.where(Shipment.order_id == order_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Shipment.ship_date.desc()))
        return count, list(result.scalars().all())

    async def get_shipment(self, db: AsyncSession, shipment_id: int, tenant_id: int) -> Shipment:
        result = await db.execute(select(Shipment).where(Shipment.id == shipment_id, Shipment.tenant_id == tenant_id))
        shipment = result.scalar_one_or_none()
        if not shipment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found")
        return shipment

    # ── Dashboard ─────────────────────────────────────────────────────────────

    async def get_dashboard_stats(self, db: AsyncSession, tenant_id: int) -> DashboardStats:
        # Total revenue (confirmed+ orders)
        rev_result = await db.execute(
            select(func.coalesce(func.sum(SalesOrder.total), 0)).where(
                SalesOrder.tenant_id == tenant_id,
                SalesOrder.state.not_in([OrderState.DRAFT, OrderState.CANCELLED]),
            )
        )
        total_revenue = Decimal(str(rev_result.scalar_one()))

        # Orders count
        orders_result = await db.execute(
            select(func.count(SalesOrder.id)).where(SalesOrder.tenant_id == tenant_id)
        )
        orders_count = orders_result.scalar_one()

        # Customers count
        cust_result = await db.execute(
            select(func.count(Customer.id)).where(Customer.tenant_id == tenant_id, Customer.is_active == True)
        )
        customers_count = cust_result.scalar_one()

        avg_order_value = total_revenue / orders_count if orders_count > 0 else Decimal("0")

        # Monthly revenue for last 12 months
        monthly_result = await db.execute(
            select(
                extract("year", SalesOrder.created_at).label("year"),
                extract("month", SalesOrder.created_at).label("month"),
                func.coalesce(func.sum(SalesOrder.total), 0).label("revenue"),
                func.count(SalesOrder.id).label("count"),
            )
            .where(
                SalesOrder.tenant_id == tenant_id,
                SalesOrder.state.not_in([OrderState.DRAFT, OrderState.CANCELLED]),
            )
            .group_by("year", "month")
            .order_by("year", "month")
            .limit(12)
        )
        monthly_rows = monthly_result.all()
        monthly_revenue = [
            MonthlyRevenue(
                month=f"{int(row.year)}-{int(row.month):02d}",
                revenue=Decimal(str(row.revenue)),
                orders_count=row.count,
            )
            for row in monthly_rows
        ]

        return DashboardStats(
            total_revenue=total_revenue,
            total_orders=orders_count,
            total_customers=customers_count,
            avg_order_value=avg_order_value,
            monthly_revenue=monthly_revenue,
        )

    async def get_orders_by_region(self, db: AsyncSession, tenant_id: int) -> List[RegionSales]:
        result = await db.execute(
            select(
                SalesOrder.region,
                func.coalesce(func.sum(SalesOrder.total), 0).label("total_revenue"),
                func.count(SalesOrder.id).label("orders_count"),
            )
            .where(
                SalesOrder.tenant_id == tenant_id,
                SalesOrder.region.is_not(None),
                SalesOrder.state.not_in([OrderState.DRAFT, OrderState.CANCELLED]),
            )
            .group_by(SalesOrder.region)
            .order_by(func.sum(SalesOrder.total).desc())
        )
        rows = result.all()
        return [
            RegionSales(
                region=row.region or "Unknown",
                total_revenue=Decimal(str(row.total_revenue)),
                orders_count=row.orders_count,
            )
            for row in rows
        ]


sales_service = SalesService()
