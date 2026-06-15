from typing import Optional, List
from datetime import datetime, timezone, date
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract, or_
from fastapi import HTTPException, status

from app.modules.sales.models import (
    Customer, PriceList, PriceListItem, SalesOrder, SalesOrderLine, Shipment,
    OrderState, ShipmentStatus, CustomerSegment,
)
from app.modules.sales.schemas import (
    CustomerCreate, CustomerUpdate,
    PriceListCreate, PriceListUpdate,
    SalesOrderCreate, SalesOrderUpdate,
    ShipOrderRequest,
    DashboardStats, MonthlyRevenue, RegionalSales,
    PriceCalculation,
)


class SalesService:

    # --- Customers ---
    async def get_customers(
        self, db: AsyncSession, tenant_id: int,
        segment: Optional[CustomerSegment] = None,
        region: Optional[str] = None,
        assigned_to: Optional[int] = None,
        search: Optional[str] = None,
        skip: int = 0, limit: int = 100,
    ) -> tuple[List[Customer], int]:
        q = select(Customer).where(Customer.tenant_id == tenant_id)
        if segment:
            q = q.where(Customer.segment == segment)
        if region:
            q = q.where(Customer.region == region)
        if assigned_to:
            q = q.where(Customer.assigned_to == assigned_to)
        if search:
            s = f"%{search}%"
            q = q.where(or_(Customer.name.ilike(s), Customer.email.ilike(s), Customer.code.ilike(s)))
        count_q = select(func.count()).select_from(q.subquery())
        total = (await db.execute(count_q)).scalar_one()
        result = await db.execute(q.offset(skip).limit(limit))
        return result.scalars().all(), total

    async def get_customer(self, db: AsyncSession, tenant_id: int, customer_id: int) -> Customer:
        result = await db.execute(select(Customer).where(Customer.id == customer_id, Customer.tenant_id == tenant_id))
        customer = result.scalar_one_or_none()
        if not customer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
        return customer

    async def create_customer(self, db: AsyncSession, tenant_id: int, data: CustomerCreate) -> Customer:
        if not data.code:
            count_result = await db.execute(select(func.count()).select_from(Customer).where(Customer.tenant_id == tenant_id))
            count = count_result.scalar_one()
            code = f"CUST-{tenant_id:04d}-{(count + 1):05d}"
        else:
            code = data.code
        customer_data = data.model_dump()
        customer_data["code"] = code
        customer = Customer(tenant_id=tenant_id, **customer_data)
        db.add(customer)
        await db.flush()
        await db.refresh(customer)
        return customer

    async def update_customer(self, db: AsyncSession, tenant_id: int, customer_id: int, data: CustomerUpdate) -> Customer:
        customer = await self.get_customer(db, tenant_id, customer_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(customer, k, v)
        await db.flush()
        await db.refresh(customer)
        return customer

    async def delete_customer(self, db: AsyncSession, tenant_id: int, customer_id: int) -> None:
        customer = await self.get_customer(db, tenant_id, customer_id)
        customer.is_active = False
        await db.flush()

    # --- Price Lists ---
    async def get_price_lists(self, db: AsyncSession, tenant_id: int) -> List[PriceList]:
        result = await db.execute(select(PriceList).where(PriceList.tenant_id == tenant_id))
        return result.scalars().all()

    async def get_price_list(self, db: AsyncSession, tenant_id: int, pl_id: int) -> PriceList:
        result = await db.execute(select(PriceList).where(PriceList.id == pl_id, PriceList.tenant_id == tenant_id))
        pl = result.scalar_one_or_none()
        if not pl:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Price list not found")
        return pl

    async def create_price_list(self, db: AsyncSession, tenant_id: int, data: PriceListCreate) -> PriceList:
        items_data = data.items
        pl_data = data.model_dump(exclude={"items"})
        pl = PriceList(tenant_id=tenant_id, **pl_data)
        db.add(pl)
        await db.flush()
        for item_data in items_data:
            item = PriceListItem(price_list_id=pl.id, **item_data.model_dump())
            db.add(item)
        await db.flush()
        await db.refresh(pl)
        return pl

    async def update_price_list(self, db: AsyncSession, tenant_id: int, pl_id: int, data: PriceListUpdate) -> PriceList:
        pl = await self.get_price_list(db, tenant_id, pl_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(pl, k, v)
        await db.flush()
        await db.refresh(pl)
        return pl

    async def delete_price_list(self, db: AsyncSession, tenant_id: int, pl_id: int) -> None:
        pl = await self.get_price_list(db, tenant_id, pl_id)
        pl.is_active = False
        await db.flush()

    # --- Sales Orders ---
    async def get_orders(
        self, db: AsyncSession, tenant_id: int,
        state: Optional[OrderState] = None,
        region: Optional[str] = None,
        customer_id: Optional[int] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        skip: int = 0, limit: int = 100,
    ) -> tuple[List[SalesOrder], int]:
        q = select(SalesOrder).where(SalesOrder.tenant_id == tenant_id)
        if state:
            q = q.where(SalesOrder.state == state)
        if region:
            q = q.where(SalesOrder.region == region)
        if customer_id:
            q = q.where(SalesOrder.customer_id == customer_id)
        if date_from:
            q = q.where(SalesOrder.order_date >= date_from)
        if date_to:
            q = q.where(SalesOrder.order_date <= date_to)
        count_q = select(func.count()).select_from(q.subquery())
        total = (await db.execute(count_q)).scalar_one()
        result = await db.execute(q.offset(skip).limit(limit))
        return result.scalars().all(), total

    async def get_order(self, db: AsyncSession, tenant_id: int, order_id: int) -> SalesOrder:
        result = await db.execute(select(SalesOrder).where(SalesOrder.id == order_id, SalesOrder.tenant_id == tenant_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sales order not found")
        return order

    async def create_order(self, db: AsyncSession, tenant_id: int, data: SalesOrderCreate) -> SalesOrder:
        lines_data = data.lines
        order_data = data.model_dump(exclude={"lines"})
        # Generate order number
        count_result = await db.execute(select(func.count()).select_from(SalesOrder).where(SalesOrder.tenant_id == tenant_id))
        count = count_result.scalar_one()
        order_number = f"SO-{tenant_id:04d}-{(count + 1):06d}"
        order = SalesOrder(tenant_id=tenant_id, number=order_number, **order_data)
        db.add(order)
        await db.flush()
        subtotal = Decimal("0")
        discount_amount = Decimal("0")
        tax_amount = Decimal("0")
        for line_data in lines_data:
            qty = Decimal(str(line_data.quantity))
            price = Decimal(str(line_data.unit_price))
            disc = Decimal(str(line_data.discount_percent))
            tax = Decimal(str(line_data.tax_rate))
            line_sub = qty * price
            disc_amt = line_sub * disc / 100
            line_after_disc = line_sub - disc_amt
            line_tax = line_after_disc * tax / 100
            line = SalesOrderLine(order_id=order.id, subtotal=line_after_disc, **line_data.model_dump())
            db.add(line)
            subtotal += line_sub
            discount_amount += disc_amt
            tax_amount += line_tax
        order.subtotal = subtotal
        order.discount_amount = discount_amount
        order.tax_amount = tax_amount
        order.total = subtotal - discount_amount + tax_amount
        await db.flush()
        await db.refresh(order)
        return order

    async def update_order(self, db: AsyncSession, tenant_id: int, order_id: int, data: SalesOrderUpdate) -> SalesOrder:
        order = await self.get_order(db, tenant_id, order_id)
        if order.state not in (OrderState.draft,):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft orders can be edited")
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(order, k, v)
        await db.flush()
        await db.refresh(order)
        return order

    async def delete_order(self, db: AsyncSession, tenant_id: int, order_id: int) -> None:
        order = await self.get_order(db, tenant_id, order_id)
        if order.state not in (OrderState.draft, OrderState.cancelled):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete a confirmed order")
        order.is_active = False
        await db.flush()

    async def confirm_order(self, db: AsyncSession, tenant_id: int, order_id: int) -> SalesOrder:
        order = await self.get_order(db, tenant_id, order_id)
        if order.state != OrderState.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft orders can be confirmed")
        order.state = OrderState.confirmed
        order.confirmed_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(order)
        return order

    async def ship_order(self, db: AsyncSession, tenant_id: int, order_id: int, data: ShipOrderRequest) -> Shipment:
        order = await self.get_order(db, tenant_id, order_id)
        if order.state not in (OrderState.confirmed, OrderState.processing):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order must be confirmed to ship")
        # Generate shipment number
        count_result = await db.execute(select(func.count()).select_from(Shipment).where(Shipment.tenant_id == tenant_id))
        count = count_result.scalar_one()
        ship_number = f"SHIP-{tenant_id:04d}-{(count + 1):06d}"
        shipment = Shipment(
            tenant_id=tenant_id,
            order_id=order_id,
            number=ship_number,
            status=ShipmentStatus.in_transit,
            carrier=data.carrier,
            tracking_number=data.tracking_number,
            ship_date=data.ship_date or date.today(),
            estimated_delivery=data.estimated_delivery,
            shipping_address=data.shipping_address or order.shipping_address,
            notes=data.notes,
        )
        db.add(shipment)
        order.state = OrderState.shipped
        await db.flush()
        await db.refresh(shipment)
        return shipment

    async def get_shipments(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[Shipment]:
        result = await db.execute(
            select(Shipment).where(Shipment.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_shipment(self, db: AsyncSession, tenant_id: int, shipment_id: int) -> Shipment:
        result = await db.execute(select(Shipment).where(Shipment.id == shipment_id, Shipment.tenant_id == tenant_id))
        shipment = result.scalar_one_or_none()
        if not shipment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found")
        return shipment

    async def get_dashboard_stats(self, db: AsyncSession, tenant_id: int) -> DashboardStats:
        # Total revenue and orders
        revenue_result = await db.execute(
            select(func.sum(SalesOrder.total), func.count()).where(
                SalesOrder.tenant_id == tenant_id,
                SalesOrder.state.in_([OrderState.confirmed, OrderState.processing, OrderState.shipped, OrderState.delivered]),
            )
        )
        row = revenue_result.one()
        total_revenue = Decimal(str(row[0] or 0))
        total_orders = row[1] or 0
        avg_order_value = total_revenue / total_orders if total_orders > 0 else Decimal("0")

        # Total customers
        cust_result = await db.execute(
            select(func.count()).select_from(Customer).where(Customer.tenant_id == tenant_id, Customer.is_active == True)
        )
        total_customers = cust_result.scalar_one()

        # Monthly revenue last 12 months
        monthly_result = await db.execute(
            select(
                extract("year", SalesOrder.order_date).label("year"),
                extract("month", SalesOrder.order_date).label("month"),
                func.sum(SalesOrder.total).label("revenue"),
                func.count().label("count"),
            ).where(
                SalesOrder.tenant_id == tenant_id,
                SalesOrder.state.in_([OrderState.confirmed, OrderState.processing, OrderState.shipped, OrderState.delivered]),
            ).group_by("year", "month").order_by("year", "month")
        )
        monthly_rows = monthly_result.all()
        monthly_revenue = [
            MonthlyRevenue(
                month=f"{int(r.year)}-{int(r.month):02d}",
                revenue=Decimal(str(r.revenue or 0)),
                orders_count=r.count,
            )
            for r in monthly_rows
        ]

        return DashboardStats(
            total_revenue=total_revenue,
            total_orders=total_orders,
            total_customers=total_customers,
            avg_order_value=avg_order_value,
            monthly_revenue=monthly_revenue,
        )

    async def get_orders_by_region(self, db: AsyncSession, tenant_id: int) -> List[RegionalSales]:
        result = await db.execute(
            select(
                SalesOrder.region,
                func.sum(SalesOrder.total).label("revenue"),
                func.count(SalesOrder.id).label("orders"),
            ).where(
                SalesOrder.tenant_id == tenant_id,
                SalesOrder.region.isnot(None),
            ).group_by(SalesOrder.region)
        )
        rows = result.all()
        sales_by_region = []
        for row in rows:
            # Count customers in region
            cust_result = await db.execute(
                select(func.count()).select_from(Customer).where(
                    Customer.tenant_id == tenant_id,
                    Customer.region == row.region,
                )
            )
            cust_count = cust_result.scalar_one()
            sales_by_region.append(RegionalSales(
                region=row.region or "Unknown",
                total_revenue=Decimal(str(row.revenue or 0)),
                orders_count=row.orders,
                customers_count=cust_count,
            ))
        return sales_by_region

    async def apply_price_list(
        self, db: AsyncSession, tenant_id: int, customer_id: int, product_id: int, qty: Decimal
    ) -> PriceCalculation:
        customer = await self.get_customer(db, tenant_id, customer_id)
        base_price = None
        discount_percent = Decimal("0")
        final_price = Decimal("0")

        if customer.price_list_id:
            # Look for matching price list item
            result = await db.execute(
                select(PriceListItem).where(
                    PriceListItem.price_list_id == customer.price_list_id,
                    PriceListItem.product_id == product_id,
                    PriceListItem.min_qty <= qty,
                ).order_by(PriceListItem.min_qty.desc())
            )
            item = result.scalars().first()
            if item:
                base_price = item.price
                discount_percent = item.discount_percent
                final_price = base_price * (1 - discount_percent / 100)

        return PriceCalculation(
            product_id=product_id,
            customer_id=customer_id,
            qty=qty,
            base_price=base_price,
            discount_percent=discount_percent,
            final_price=final_price,
        )


sales_service = SalesService()
