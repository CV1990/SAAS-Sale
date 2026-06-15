from typing import Optional, List
from datetime import datetime, timezone, date
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status

from app.modules.erp.purchase.models import (
    Supplier, PurchaseOrder, PurchaseOrderLine, GoodsReceipt, GoodsReceiptLine,
    PurchaseOrderStatus, GoodsReceiptStatus,
)
from app.modules.erp.purchase.schemas import (
    SupplierCreate, SupplierUpdate,
    PurchaseOrderCreate, PurchaseOrderUpdate,
    GoodsReceiptCreate,
    SupplierPerformance,
)


class PurchaseService:

    # --- Suppliers ---
    async def get_suppliers(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[Supplier]:
        result = await db.execute(
            select(Supplier).where(Supplier.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_supplier(self, db: AsyncSession, tenant_id: int, supplier_id: int) -> Supplier:
        result = await db.execute(select(Supplier).where(Supplier.id == supplier_id, Supplier.tenant_id == tenant_id))
        supplier = result.scalar_one_or_none()
        if not supplier:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found")
        return supplier

    async def create_supplier(self, db: AsyncSession, tenant_id: int, data: SupplierCreate) -> Supplier:
        # Generate supplier code if not provided
        if not data.code:
            count_result = await db.execute(select(func.count()).select_from(Supplier).where(Supplier.tenant_id == tenant_id))
            count = count_result.scalar_one()
            code = f"SUP-{tenant_id:04d}-{(count + 1):05d}"
        else:
            code = data.code
        supplier_data = data.model_dump()
        supplier_data["code"] = code
        supplier = Supplier(tenant_id=tenant_id, **supplier_data)
        db.add(supplier)
        await db.flush()
        await db.refresh(supplier)
        return supplier

    async def update_supplier(self, db: AsyncSession, tenant_id: int, supplier_id: int, data: SupplierUpdate) -> Supplier:
        supplier = await self.get_supplier(db, tenant_id, supplier_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(supplier, k, v)
        await db.flush()
        await db.refresh(supplier)
        return supplier

    async def delete_supplier(self, db: AsyncSession, tenant_id: int, supplier_id: int) -> None:
        supplier = await self.get_supplier(db, tenant_id, supplier_id)
        supplier.is_active = False
        await db.flush()

    # --- Purchase Orders ---
    async def get_purchase_orders(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[PurchaseOrder]:
        result = await db.execute(
            select(PurchaseOrder).where(PurchaseOrder.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_purchase_order(self, db: AsyncSession, tenant_id: int, order_id: int) -> PurchaseOrder:
        result = await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == order_id, PurchaseOrder.tenant_id == tenant_id))
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found")
        return order

    async def create_purchase_order(self, db: AsyncSession, tenant_id: int, data: PurchaseOrderCreate, user_id: int) -> PurchaseOrder:
        lines_data = data.lines
        order_data = data.model_dump(exclude={"lines"})
        # Generate PO number
        count_result = await db.execute(select(func.count()).select_from(PurchaseOrder).where(PurchaseOrder.tenant_id == tenant_id))
        count = count_result.scalar_one()
        po_number = f"PO-{tenant_id:04d}-{(count + 1):06d}"
        order = PurchaseOrder(tenant_id=tenant_id, number=po_number, created_by=user_id, **order_data)
        db.add(order)
        await db.flush()
        subtotal = Decimal("0")
        tax_amount = Decimal("0")
        for line_data in lines_data:
            qty = Decimal(str(line_data.quantity))
            price = Decimal(str(line_data.unit_price))
            discount = Decimal(str(line_data.discount))
            tax_rate = Decimal(str(line_data.tax_rate))
            line_sub = qty * price * (1 - discount / 100)
            line_tax = line_sub * tax_rate / 100
            line = PurchaseOrderLine(order_id=order.id, subtotal=line_sub, **line_data.model_dump())
            db.add(line)
            subtotal += line_sub
            tax_amount += line_tax
        order.subtotal = subtotal
        order.tax_amount = tax_amount
        order.total = subtotal + tax_amount
        await db.flush()
        await db.refresh(order)
        return order

    async def update_purchase_order(self, db: AsyncSession, tenant_id: int, order_id: int, data: PurchaseOrderUpdate) -> PurchaseOrder:
        order = await self.get_purchase_order(db, tenant_id, order_id)
        if order.status not in (PurchaseOrderStatus.draft, PurchaseOrderStatus.sent):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot edit confirmed or received purchase orders")
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(order, k, v)
        await db.flush()
        await db.refresh(order)
        return order

    async def confirm_order(self, db: AsyncSession, tenant_id: int, order_id: int, user_id: int) -> PurchaseOrder:
        order = await self.get_purchase_order(db, tenant_id, order_id)
        if order.status not in (PurchaseOrderStatus.draft, PurchaseOrderStatus.sent):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order is already confirmed or received")
        if not order.lines:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot confirm an order with no lines")
        order.status = PurchaseOrderStatus.confirmed
        order.confirmed_by = user_id
        order.confirmed_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(order)
        return order

    async def receive_goods(self, db: AsyncSession, tenant_id: int, order_id: int, receipt_data: GoodsReceiptCreate, user_id: int) -> GoodsReceipt:
        order = await self.get_purchase_order(db, tenant_id, order_id)
        if order.status != PurchaseOrderStatus.confirmed:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only confirmed orders can receive goods")

        lines_data = receipt_data.lines
        # Generate GR number
        count_result = await db.execute(select(func.count()).select_from(GoodsReceipt).where(GoodsReceipt.tenant_id == tenant_id))
        count = count_result.scalar_one()
        gr_number = f"GR-{tenant_id:04d}-{(count + 1):06d}"

        receipt = GoodsReceipt(
            tenant_id=tenant_id,
            purchase_order_id=order_id,
            number=gr_number,
            status=GoodsReceiptStatus.done,
            receipt_date=receipt_data.receipt_date or date.today(),
            warehouse_id=receipt_data.warehouse_id,
            notes=receipt_data.notes,
            received_by=user_id,
        )
        db.add(receipt)
        await db.flush()
        for line_data in lines_data:
            line = GoodsReceiptLine(receipt_id=receipt.id, **line_data.model_dump())
            db.add(line)
            # Update received qty on PO line
            if line_data.purchase_order_line_id:
                pol_result = await db.execute(select(PurchaseOrderLine).where(PurchaseOrderLine.id == line_data.purchase_order_line_id))
                pol = pol_result.scalar_one_or_none()
                if pol:
                    pol.received_qty = Decimal(str(pol.received_qty or 0)) + Decimal(str(line_data.quantity_received))

        order.status = PurchaseOrderStatus.received
        await db.flush()
        await db.refresh(receipt)
        return receipt

    async def get_goods_receipts(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[GoodsReceipt]:
        result = await db.execute(
            select(GoodsReceipt).where(GoodsReceipt.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_supplier_performance(self, db: AsyncSession, tenant_id: int) -> List[SupplierPerformance]:
        suppliers_result = await db.execute(select(Supplier).where(Supplier.tenant_id == tenant_id, Supplier.is_active == True))
        suppliers = suppliers_result.scalars().all()
        result = []
        for supplier in suppliers:
            orders_result = await db.execute(
                select(PurchaseOrder).where(
                    PurchaseOrder.supplier_id == supplier.id,
                    PurchaseOrder.tenant_id == tenant_id,
                )
            )
            orders = orders_result.scalars().all()
            total_orders = len(orders)
            confirmed = sum(1 for o in orders if o.status in (PurchaseOrderStatus.confirmed, PurchaseOrderStatus.received))
            received = sum(1 for o in orders if o.status == PurchaseOrderStatus.received)
            # On-time rate: received before expected_date
            on_time = sum(
                1 for o in orders
                if o.status == PurchaseOrderStatus.received
                and o.expected_date
                and o.confirmed_at
                and o.confirmed_at.date() <= o.expected_date
            )
            on_time_rate = (on_time / received * 100) if received > 0 else 0.0
            total_value = sum(Decimal(str(o.total or 0)) for o in orders)
            result.append(SupplierPerformance(
                supplier_id=supplier.id,
                supplier_name=supplier.name,
                total_orders=total_orders,
                confirmed_orders=confirmed,
                received_orders=received,
                on_time_rate=on_time_rate,
                total_value=total_value,
            ))
        return result


purchase_service = PurchaseService()
