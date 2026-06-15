from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.modules.erp.purchase.models import (
    Supplier, PurchaseOrder, PurchaseOrderLine, GoodsReceipt, GoodsReceiptLine,
    POStatus, ReceiptStatus
)
from app.modules.erp.purchase.schemas import (
    SupplierCreate, SupplierUpdate,
    PurchaseOrderCreate, PurchaseOrderUpdate,
    GoodsReceiptCreate,
    SupplierPerformance,
)


class PurchaseService:
    # ── Suppliers ─────────────────────────────────────────────────────────────

    async def get_suppliers(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[Supplier]]:
        query = select(Supplier).where(Supplier.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_supplier(self, db: AsyncSession, supplier_id: int, tenant_id: int) -> Supplier:
        result = await db.execute(select(Supplier).where(Supplier.id == supplier_id, Supplier.tenant_id == tenant_id))
        supplier = result.scalar_one_or_none()
        if not supplier:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found")
        return supplier

    async def create_supplier(self, db: AsyncSession, tenant_id: int, data: SupplierCreate) -> Supplier:
        supplier = Supplier(tenant_id=tenant_id, **data.model_dump())
        db.add(supplier)
        await db.flush()
        await db.refresh(supplier)
        return supplier

    async def update_supplier(self, db: AsyncSession, supplier_id: int, tenant_id: int, data: SupplierUpdate) -> Supplier:
        supplier = await self.get_supplier(db, supplier_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(supplier, field, value)
        db.add(supplier)
        await db.flush()
        await db.refresh(supplier)
        return supplier

    async def delete_supplier(self, db: AsyncSession, supplier_id: int, tenant_id: int) -> None:
        supplier = await self.get_supplier(db, supplier_id, tenant_id)
        supplier.is_active = False
        db.add(supplier)
        await db.flush()

    # ── Purchase Orders ───────────────────────────────────────────────────────

    async def _compute_po_totals(self, order: PurchaseOrder) -> None:
        amount_untaxed = Decimal("0")
        amount_tax = Decimal("0")
        for line in order.lines:
            qty = Decimal(str(line.quantity))
            price = Decimal(str(line.unit_price))
            tax_rate = Decimal(str(line.tax_rate)) / 100
            subtotal = qty * price
            line.subtotal = subtotal
            amount_untaxed += subtotal
            amount_tax += subtotal * tax_rate
        order.amount_untaxed = amount_untaxed
        order.amount_tax = amount_tax
        order.amount_total = amount_untaxed + amount_tax

    async def get_purchase_orders(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 50) -> Tuple[int, List[PurchaseOrder]]:
        query = select(PurchaseOrder).where(PurchaseOrder.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(PurchaseOrder.created_at.desc()))
        return count, list(result.scalars().all())

    async def get_purchase_order(self, db: AsyncSession, order_id: int, tenant_id: int) -> PurchaseOrder:
        result = await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == order_id, PurchaseOrder.tenant_id == tenant_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found")
        return order

    async def create_purchase_order(self, db: AsyncSession, tenant_id: int, data: PurchaseOrderCreate) -> PurchaseOrder:
        lines_data = data.model_dump(exclude={"lines"})
        order = PurchaseOrder(tenant_id=tenant_id, **lines_data)
        for line_data in data.lines:
            line = PurchaseOrderLine(**line_data.model_dump())
            order.lines.append(line)
        await self._compute_po_totals(order)
        db.add(order)
        await db.flush()
        await db.refresh(order)
        return order

    async def update_purchase_order(self, db: AsyncSession, order_id: int, tenant_id: int, data: PurchaseOrderUpdate) -> PurchaseOrder:
        order = await self.get_purchase_order(db, order_id, tenant_id)
        if order.status not in (POStatus.draft,):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft orders can be edited")
        update_data = data.model_dump(exclude_unset=True, exclude={"lines"})
        for field, value in update_data.items():
            setattr(order, field, value)
        if data.lines is not None:
            for line in order.lines:
                await db.delete(line)
            order.lines = []
            for line_data in data.lines:
                line = PurchaseOrderLine(**line_data.model_dump())
                order.lines.append(line)
            await self._compute_po_totals(order)
        db.add(order)
        await db.flush()
        await db.refresh(order)
        return order

    async def confirm_order(self, db: AsyncSession, order_id: int, tenant_id: int) -> PurchaseOrder:
        order = await self.get_purchase_order(db, order_id, tenant_id)
        if order.status != POStatus.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft orders can be confirmed")
        if not order.lines:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot confirm an order with no lines")
        # Generate PO number
        count = (await db.execute(select(func.count(PurchaseOrder.id)).where(PurchaseOrder.tenant_id == tenant_id))).scalar_one()
        order.number = f"PO-{tenant_id:04d}-{count:06d}"
        order.status = POStatus.confirmed
        order.confirmed_at = datetime.now(timezone.utc)
        db.add(order)
        await db.flush()
        await db.refresh(order)
        return order

    async def delete_purchase_order(self, db: AsyncSession, order_id: int, tenant_id: int) -> None:
        order = await self.get_purchase_order(db, order_id, tenant_id)
        if order.status in (POStatus.received,):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete a received order")
        order.is_active = False
        order.status = POStatus.cancelled
        db.add(order)
        await db.flush()

    async def receive_goods(self, db: AsyncSession, order_id: int, tenant_id: int, data: GoodsReceiptCreate, user_id: int) -> GoodsReceipt:
        order = await self.get_purchase_order(db, order_id, tenant_id)
        if order.status not in (POStatus.confirmed, POStatus.partial):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order must be confirmed before receiving goods")

        count = (await db.execute(select(func.count(GoodsReceipt.id)).where(GoodsReceipt.tenant_id == tenant_id))).scalar_one()
        receipt_number = f"GR-{tenant_id:04d}-{count + 1:06d}"

        receipt = GoodsReceipt(
            tenant_id=tenant_id,
            order_id=order_id,
            number=receipt_number,
            status=ReceiptStatus.done,
            received_at=datetime.now(timezone.utc),
            received_by=user_id,
            warehouse_id=data.warehouse_id,
            notes=data.notes,
        )

        for line_data in data.lines:
            line = GoodsReceiptLine(**line_data.model_dump())
            receipt.lines.append(line)
            # Update PO line received quantity
            if line_data.order_line_id:
                result = await db.execute(select(PurchaseOrderLine).where(PurchaseOrderLine.id == line_data.order_line_id))
                po_line = result.scalar_one_or_none()
                if po_line:
                    po_line.quantity_received = Decimal(str(po_line.quantity_received or 0)) + Decimal(str(line_data.quantity_received))
                    db.add(po_line)

        # Check if fully received
        await db.flush()
        result = await db.execute(select(PurchaseOrderLine).where(PurchaseOrderLine.order_id == order_id))
        all_lines = result.scalars().all()
        fully_received = all(Decimal(str(l.quantity_received)) >= Decimal(str(l.quantity)) for l in all_lines)
        order.status = POStatus.received if fully_received else POStatus.partial
        db.add(order)
        db.add(receipt)
        await db.flush()
        await db.refresh(receipt)
        return receipt

    # ── Goods Receipts ────────────────────────────────────────────────────────

    async def get_goods_receipts(self, db: AsyncSession, tenant_id: int, order_id: Optional[int] = None, skip: int = 0, limit: int = 50) -> Tuple[int, List[GoodsReceipt]]:
        query = select(GoodsReceipt).where(GoodsReceipt.tenant_id == tenant_id)
        if order_id:
            query = query.where(GoodsReceipt.order_id == order_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(GoodsReceipt.received_at.desc()))
        return count, list(result.scalars().all())

    async def get_supplier_performance(self, db: AsyncSession, tenant_id: int) -> List[SupplierPerformance]:
        result = await db.execute(
            select(
                Supplier.id,
                Supplier.name,
                func.count(PurchaseOrder.id).label("total_orders"),
                func.coalesce(func.sum(PurchaseOrder.amount_total), 0).label("total_value"),
            )
            .outerjoin(PurchaseOrder, PurchaseOrder.supplier_id == Supplier.id)
            .where(Supplier.tenant_id == tenant_id)
            .group_by(Supplier.id, Supplier.name)
        )
        rows = result.all()
        performance = []
        for row in rows:
            # Simplified on-time rate based on received vs total
            on_time_result = await db.execute(
                select(func.count(PurchaseOrder.id)).where(
                    PurchaseOrder.supplier_id == row.id,
                    PurchaseOrder.status == POStatus.received,
                    PurchaseOrder.tenant_id == tenant_id,
                )
            )
            received_count = on_time_result.scalar_one()
            rate = (received_count / row.total_orders * 100) if row.total_orders > 0 else 0.0
            performance.append(SupplierPerformance(
                supplier_id=row.id,
                supplier_name=row.name,
                total_orders=row.total_orders,
                total_value=Decimal(str(row.total_value)),
                on_time_delivery_rate=round(rate, 2),
            ))
        return performance


purchase_service = PurchaseService()
