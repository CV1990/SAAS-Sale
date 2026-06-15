from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from fastapi import HTTPException, status
from app.modules.inventory.models import (
    ProductCategory, Product, Warehouse, Location, StockMove, StockQuant, Lot,
    MoveType, MoveState
)
from app.modules.inventory.schemas import (
    ProductCategoryCreate, ProductCategoryUpdate,
    ProductCreate, ProductUpdate,
    WarehouseCreate, WarehouseUpdate,
    LocationCreate, LocationUpdate,
    StockMoveCreate,
    StockOverviewResponse, StockQuantResponse,
    InventoryAdjustment,
)


class InventoryService:
    # ── Product Categories ────────────────────────────────────────────────────

    async def get_categories(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[ProductCategory]]:
        query = select(ProductCategory).where(ProductCategory.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_category(self, db: AsyncSession, cat_id: int, tenant_id: int) -> ProductCategory:
        result = await db.execute(select(ProductCategory).where(ProductCategory.id == cat_id, ProductCategory.tenant_id == tenant_id))
        cat = result.scalar_one_or_none()
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
        return cat

    async def create_category(self, db: AsyncSession, tenant_id: int, data: ProductCategoryCreate) -> ProductCategory:
        cat = ProductCategory(tenant_id=tenant_id, **data.model_dump())
        db.add(cat)
        await db.flush()
        await db.refresh(cat)
        return cat

    async def update_category(self, db: AsyncSession, cat_id: int, tenant_id: int, data: ProductCategoryUpdate) -> ProductCategory:
        cat = await self.get_category(db, cat_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(cat, field, value)
        db.add(cat)
        await db.flush()
        await db.refresh(cat)
        return cat

    async def delete_category(self, db: AsyncSession, cat_id: int, tenant_id: int) -> None:
        cat = await self.get_category(db, cat_id, tenant_id)
        cat.is_active = False
        db.add(cat)
        await db.flush()

    # ── Products ─────────────────────────────────────────────────────────────

    async def get_products(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100, search: Optional[str] = None) -> Tuple[int, List[Product]]:
        query = select(Product).where(Product.tenant_id == tenant_id)
        if search:
            term = f"%{search}%"
            query = query.where(or_(Product.name.ilike(term), Product.sku.ilike(term), Product.barcode.ilike(term)))
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_product(self, db: AsyncSession, product_id: int, tenant_id: int) -> Product:
        result = await db.execute(select(Product).where(Product.id == product_id, Product.tenant_id == tenant_id))
        prod = result.scalar_one_or_none()
        if not prod:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        return prod

    async def create_product(self, db: AsyncSession, tenant_id: int, data: ProductCreate) -> Product:
        prod = Product(tenant_id=tenant_id, **data.model_dump())
        db.add(prod)
        await db.flush()
        await db.refresh(prod)
        return prod

    async def update_product(self, db: AsyncSession, product_id: int, tenant_id: int, data: ProductUpdate) -> Product:
        prod = await self.get_product(db, product_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(prod, field, value)
        db.add(prod)
        await db.flush()
        await db.refresh(prod)
        return prod

    async def delete_product(self, db: AsyncSession, product_id: int, tenant_id: int) -> None:
        prod = await self.get_product(db, product_id, tenant_id)
        prod.is_active = False
        db.add(prod)
        await db.flush()

    # ── Warehouses ────────────────────────────────────────────────────────────

    async def get_warehouses(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[Warehouse]]:
        query = select(Warehouse).where(Warehouse.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_warehouse(self, db: AsyncSession, wh_id: int, tenant_id: int) -> Warehouse:
        result = await db.execute(select(Warehouse).where(Warehouse.id == wh_id, Warehouse.tenant_id == tenant_id))
        wh = result.scalar_one_or_none()
        if not wh:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found")
        return wh

    async def create_warehouse(self, db: AsyncSession, tenant_id: int, data: WarehouseCreate) -> Warehouse:
        wh = Warehouse(tenant_id=tenant_id, **data.model_dump())
        db.add(wh)
        await db.flush()
        await db.refresh(wh)
        return wh

    async def update_warehouse(self, db: AsyncSession, wh_id: int, tenant_id: int, data: WarehouseUpdate) -> Warehouse:
        wh = await self.get_warehouse(db, wh_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(wh, field, value)
        db.add(wh)
        await db.flush()
        await db.refresh(wh)
        return wh

    async def delete_warehouse(self, db: AsyncSession, wh_id: int, tenant_id: int) -> None:
        wh = await self.get_warehouse(db, wh_id, tenant_id)
        wh.is_active = False
        db.add(wh)
        await db.flush()

    # ── Locations ─────────────────────────────────────────────────────────────

    async def get_locations(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[Location]]:
        query = select(Location).where(Location.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_location(self, db: AsyncSession, loc_id: int, tenant_id: int) -> Location:
        result = await db.execute(select(Location).where(Location.id == loc_id, Location.tenant_id == tenant_id))
        loc = result.scalar_one_or_none()
        if not loc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found")
        return loc

    async def create_location(self, db: AsyncSession, tenant_id: int, data: LocationCreate) -> Location:
        loc = Location(tenant_id=tenant_id, **data.model_dump())
        db.add(loc)
        await db.flush()
        await db.refresh(loc)
        return loc

    async def update_location(self, db: AsyncSession, loc_id: int, tenant_id: int, data: LocationUpdate) -> Location:
        loc = await self.get_location(db, loc_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(loc, field, value)
        db.add(loc)
        await db.flush()
        await db.refresh(loc)
        return loc

    async def delete_location(self, db: AsyncSession, loc_id: int, tenant_id: int) -> None:
        loc = await self.get_location(db, loc_id, tenant_id)
        loc.is_active = False
        db.add(loc)
        await db.flush()

    # ── Stock Moves ───────────────────────────────────────────────────────────

    async def get_stock_moves(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[StockMove]]:
        query = select(StockMove).where(StockMove.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(StockMove.created_at.desc()))
        return count, list(result.scalars().all())

    async def get_stock_move(self, db: AsyncSession, move_id: int, tenant_id: int) -> StockMove:
        result = await db.execute(select(StockMove).where(StockMove.id == move_id, StockMove.tenant_id == tenant_id))
        move = result.scalar_one_or_none()
        if not move:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stock move not found")
        return move

    async def create_stock_move(self, db: AsyncSession, tenant_id: int, data: StockMoveCreate) -> StockMove:
        move = StockMove(tenant_id=tenant_id, **data.model_dump())
        db.add(move)
        await db.flush()
        await db.refresh(move)
        return move

    async def do_stock_move(self, db: AsyncSession, move_id: int, tenant_id: int) -> StockMove:
        move = await self.get_stock_move(db, move_id, tenant_id)
        if move.state != MoveState.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft moves can be confirmed")

        qty = Decimal(str(move.quantity))

        # Deduct from source location
        if move.from_location_id:
            await self._update_quant(db, tenant_id, move.product_id, move.from_location_id, move.lot_id, -qty)

        # Add to destination location
        if move.to_location_id:
            await self._update_quant(db, tenant_id, move.product_id, move.to_location_id, move.lot_id, qty)

        move.state = MoveState.done
        move.quantity_done = qty
        move.done_at = datetime.now(timezone.utc)
        db.add(move)
        await db.flush()
        await db.refresh(move)
        return move

    async def _update_quant(
        self, db: AsyncSession, tenant_id: int, product_id: int,
        location_id: int, lot_id: Optional[int], delta: Decimal
    ) -> None:
        result = await db.execute(
            select(StockQuant).where(
                StockQuant.product_id == product_id,
                StockQuant.location_id == location_id,
                StockQuant.lot_id == lot_id,
            )
        )
        quant = result.scalar_one_or_none()
        if quant:
            quant.quantity = Decimal(str(quant.quantity)) + delta
            db.add(quant)
        else:
            quant = StockQuant(
                tenant_id=tenant_id,
                product_id=product_id,
                location_id=location_id,
                lot_id=lot_id,
                quantity=delta,
                reserved_quantity=Decimal("0"),
            )
            db.add(quant)
        await db.flush()

    async def get_stock_overview(self, db: AsyncSession, tenant_id: int, warehouse_id: Optional[int] = None) -> StockOverviewResponse:
        query = (
            select(
                StockQuant.product_id,
                Product.name.label("product_name"),
                Product.sku.label("product_sku"),
                Product.reorder_point,
                StockQuant.location_id,
                Location.name.label("location_name"),
                StockQuant.lot_id,
                StockQuant.quantity,
                StockQuant.reserved_quantity,
            )
            .join(Product, Product.id == StockQuant.product_id)
            .join(Location, Location.id == StockQuant.location_id)
            .where(StockQuant.tenant_id == tenant_id)
        )
        if warehouse_id:
            query = query.where(Location.warehouse_id == warehouse_id)

        result = await db.execute(query)
        rows = result.all()
        items = []
        for row in rows:
            qty = Decimal(str(row.quantity))
            reserved = Decimal(str(row.reserved_quantity))
            available = qty - reserved
            reorder_point = Decimal(str(row.reorder_point or 0))
            items.append(StockQuantResponse(
                product_id=row.product_id,
                product_name=row.product_name,
                product_sku=row.product_sku,
                location_id=row.location_id,
                location_name=row.location_name,
                lot_id=row.lot_id,
                quantity=qty,
                reserved_quantity=reserved,
                available_quantity=available,
                reorder_alert=available <= reorder_point,
            ))
        return StockOverviewResponse(items=items, total=len(items))

    async def get_product_stock(self, db: AsyncSession, product_id: int, tenant_id: int, warehouse_id: Optional[int] = None) -> List[StockQuantResponse]:
        query = (
            select(StockQuant, Location, Product)
            .join(Location, Location.id == StockQuant.location_id)
            .join(Product, Product.id == StockQuant.product_id)
            .where(StockQuant.product_id == product_id, StockQuant.tenant_id == tenant_id)
        )
        if warehouse_id:
            query = query.where(Location.warehouse_id == warehouse_id)
        result = await db.execute(query)
        rows = result.all()
        items = []
        for quant, location, product in rows:
            qty = Decimal(str(quant.quantity))
            reserved = Decimal(str(quant.reserved_quantity))
            available = qty - reserved
            items.append(StockQuantResponse(
                product_id=quant.product_id,
                product_name=product.name,
                product_sku=product.sku,
                location_id=quant.location_id,
                location_name=location.name,
                lot_id=quant.lot_id,
                quantity=qty,
                reserved_quantity=reserved,
                available_quantity=available,
                reorder_alert=available <= Decimal(str(product.reorder_point or 0)),
            ))
        return items

    async def adjust_inventory(self, db: AsyncSession, tenant_id: int, data: InventoryAdjustment) -> StockMove:
        move = StockMove(
            tenant_id=tenant_id,
            product_id=data.product_id,
            lot_id=data.lot_id,
            type=MoveType.adjustment,
            from_location_id=None,
            to_location_id=data.location_id if data.quantity > 0 else None,
            from_location_id_adj=data.location_id if data.quantity < 0 else None,
            quantity=abs(data.quantity),
            reason=data.reason,
        )
        # Simpler approach
        move2 = StockMove(
            tenant_id=tenant_id,
            product_id=data.product_id,
            lot_id=data.lot_id,
            type=MoveType.adjustment,
            to_location_id=data.location_id if data.quantity >= 0 else None,
            from_location_id=data.location_id if data.quantity < 0 else None,
            quantity=abs(data.quantity),
            reason=data.reason,
            state=MoveState.draft,
        )
        db.add(move2)
        await db.flush()
        await self._update_quant(db, tenant_id, data.product_id, data.location_id, data.lot_id, data.quantity)
        move2.state = MoveState.done
        move2.quantity_done = abs(data.quantity)
        move2.done_at = datetime.now(timezone.utc)
        db.add(move2)
        await db.flush()
        await db.refresh(move2)
        return move2


inventory_service = InventoryService()
