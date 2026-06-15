from typing import Optional, List
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from fastapi import HTTPException, status

from app.modules.inventory.models import (
    ProductCategory, Product, Warehouse, Location, StockMove, StockQuant, Lot,
    StockMoveState, StockMoveType,
)
from app.modules.inventory.schemas import (
    ProductCategoryCreate, ProductCategoryUpdate,
    ProductCreate, ProductUpdate,
    WarehouseCreate, WarehouseUpdate,
    LocationCreate, LocationUpdate,
    StockMoveCreate,
    LotCreate,
    StockOverviewItem,
    ProductStockByLocation,
    InventoryAdjustment,
)


class InventoryService:

    # --- Product Categories ---
    async def get_categories(self, db: AsyncSession, tenant_id: int) -> List[ProductCategory]:
        result = await db.execute(select(ProductCategory).where(ProductCategory.tenant_id == tenant_id))
        return result.scalars().all()

    async def get_category(self, db: AsyncSession, tenant_id: int, cat_id: int) -> ProductCategory:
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

    async def update_category(self, db: AsyncSession, tenant_id: int, cat_id: int, data: ProductCategoryUpdate) -> ProductCategory:
        cat = await self.get_category(db, tenant_id, cat_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(cat, k, v)
        await db.flush()
        await db.refresh(cat)
        return cat

    async def delete_category(self, db: AsyncSession, tenant_id: int, cat_id: int) -> None:
        cat = await self.get_category(db, tenant_id, cat_id)
        cat.is_active = False
        await db.flush()

    # --- Products ---
    async def get_products(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[Product]:
        result = await db.execute(
            select(Product).where(Product.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_product(self, db: AsyncSession, tenant_id: int, product_id: int) -> Product:
        result = await db.execute(select(Product).where(Product.id == product_id, Product.tenant_id == tenant_id))
        product = result.scalar_one_or_none()
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        return product

    async def create_product(self, db: AsyncSession, tenant_id: int, data: ProductCreate) -> Product:
        if not data.code:
            count_result = await db.execute(select(func.count()).select_from(Product).where(Product.tenant_id == tenant_id))
            count = count_result.scalar_one()
            code = f"PROD-{tenant_id:04d}-{(count + 1):05d}"
        else:
            code = data.code
        product_data = data.model_dump()
        product_data["code"] = code
        product = Product(tenant_id=tenant_id, **product_data)
        db.add(product)
        await db.flush()
        await db.refresh(product)
        return product

    async def update_product(self, db: AsyncSession, tenant_id: int, product_id: int, data: ProductUpdate) -> Product:
        product = await self.get_product(db, tenant_id, product_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(product, k, v)
        await db.flush()
        await db.refresh(product)
        return product

    async def delete_product(self, db: AsyncSession, tenant_id: int, product_id: int) -> None:
        product = await self.get_product(db, tenant_id, product_id)
        product.is_active = False
        await db.flush()

    # --- Warehouses ---
    async def get_warehouses(self, db: AsyncSession, tenant_id: int) -> List[Warehouse]:
        result = await db.execute(select(Warehouse).where(Warehouse.tenant_id == tenant_id))
        return result.scalars().all()

    async def get_warehouse(self, db: AsyncSession, tenant_id: int, warehouse_id: int) -> Warehouse:
        result = await db.execute(select(Warehouse).where(Warehouse.id == warehouse_id, Warehouse.tenant_id == tenant_id))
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

    async def update_warehouse(self, db: AsyncSession, tenant_id: int, warehouse_id: int, data: WarehouseUpdate) -> Warehouse:
        wh = await self.get_warehouse(db, tenant_id, warehouse_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(wh, k, v)
        await db.flush()
        await db.refresh(wh)
        return wh

    async def delete_warehouse(self, db: AsyncSession, tenant_id: int, warehouse_id: int) -> None:
        wh = await self.get_warehouse(db, tenant_id, warehouse_id)
        wh.is_active = False
        await db.flush()

    # --- Locations ---
    async def get_locations(self, db: AsyncSession, tenant_id: int) -> List[Location]:
        result = await db.execute(select(Location).where(Location.tenant_id == tenant_id))
        return result.scalars().all()

    async def get_location(self, db: AsyncSession, tenant_id: int, location_id: int) -> Location:
        result = await db.execute(select(Location).where(Location.id == location_id, Location.tenant_id == tenant_id))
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

    async def update_location(self, db: AsyncSession, tenant_id: int, location_id: int, data: LocationUpdate) -> Location:
        loc = await self.get_location(db, tenant_id, location_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(loc, k, v)
        await db.flush()
        await db.refresh(loc)
        return loc

    async def delete_location(self, db: AsyncSession, tenant_id: int, location_id: int) -> None:
        loc = await self.get_location(db, tenant_id, location_id)
        loc.is_active = False
        await db.flush()

    # --- Stock Moves ---
    async def get_stock_moves(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[StockMove]:
        result = await db.execute(
            select(StockMove).where(StockMove.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_stock_move(self, db: AsyncSession, tenant_id: int, move_id: int) -> StockMove:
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

    async def do_stock_move(self, db: AsyncSession, tenant_id: int, move_id: int) -> StockMove:
        move = await self.get_stock_move(db, tenant_id, move_id)
        if move.state != StockMoveState.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft moves can be confirmed")

        # Update source location quant (decrease)
        if move.source_location_id:
            src_quant_result = await db.execute(
                select(StockQuant).where(
                    StockQuant.product_id == move.product_id,
                    StockQuant.location_id == move.source_location_id,
                    StockQuant.lot_id == move.lot_id,
                    StockQuant.tenant_id == tenant_id,
                )
            )
            src_quant = src_quant_result.scalar_one_or_none()
            if src_quant:
                src_quant.quantity = Decimal(str(src_quant.quantity)) - Decimal(str(move.quantity))
            else:
                # Allow negative for virtual locations
                new_quant = StockQuant(
                    tenant_id=tenant_id,
                    product_id=move.product_id,
                    location_id=move.source_location_id,
                    lot_id=move.lot_id,
                    quantity=-Decimal(str(move.quantity)),
                )
                db.add(new_quant)

        # Update dest location quant (increase)
        if move.dest_location_id:
            dst_quant_result = await db.execute(
                select(StockQuant).where(
                    StockQuant.product_id == move.product_id,
                    StockQuant.location_id == move.dest_location_id,
                    StockQuant.lot_id == move.lot_id,
                    StockQuant.tenant_id == tenant_id,
                )
            )
            dst_quant = dst_quant_result.scalar_one_or_none()
            if dst_quant:
                dst_quant.quantity = Decimal(str(dst_quant.quantity)) + Decimal(str(move.quantity))
            else:
                new_quant = StockQuant(
                    tenant_id=tenant_id,
                    product_id=move.product_id,
                    location_id=move.dest_location_id,
                    lot_id=move.lot_id,
                    quantity=Decimal(str(move.quantity)),
                    unit_cost=move.unit_cost,
                )
                db.add(new_quant)

        move.state = StockMoveState.done
        move.done_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(move)
        return move

    # --- Stock Overview ---
    async def get_stock_overview(self, db: AsyncSession, tenant_id: int, warehouse_id: Optional[int] = None) -> List[StockOverviewItem]:
        products_result = await db.execute(
            select(Product).where(Product.tenant_id == tenant_id, Product.is_active == True, Product.is_tracked == True)
        )
        products = products_result.scalars().all()
        result = []
        for product in products:
            q = select(
                func.sum(StockQuant.quantity),
                func.sum(StockQuant.reserved_qty),
            ).where(StockQuant.product_id == product.id, StockQuant.tenant_id == tenant_id)
            if warehouse_id:
                q = q.join(Location, StockQuant.location_id == Location.id).where(Location.warehouse_id == warehouse_id)
            quant_result = await db.execute(q)
            row = quant_result.one()
            total_qty = Decimal(str(row[0] or 0))
            reserved_qty = Decimal(str(row[1] or 0))
            available = total_qty - reserved_qty
            reorder = product.reorder_point
            result.append(StockOverviewItem(
                product_id=product.id,
                product_name=product.name,
                product_code=product.code,
                uom=product.uom,
                total_qty=total_qty,
                reserved_qty=reserved_qty,
                available_qty=available,
                reorder_point=reorder,
                needs_reorder=bool(reorder and available <= reorder),
            ))
        return result

    async def get_product_stock(self, db: AsyncSession, tenant_id: int, product_id: int, warehouse_id: Optional[int] = None) -> List[ProductStockByLocation]:
        await self.get_product(db, tenant_id, product_id)
        q = select(StockQuant, Location).join(Location, StockQuant.location_id == Location.id).where(
            StockQuant.product_id == product_id,
            StockQuant.tenant_id == tenant_id,
        )
        if warehouse_id:
            q = q.where(Location.warehouse_id == warehouse_id)
        result_q = await db.execute(q)
        rows = result_q.all()
        return [
            ProductStockByLocation(
                location_id=quant.location_id,
                location_name=loc.name,
                quantity=Decimal(str(quant.quantity)),
                reserved_qty=Decimal(str(quant.reserved_qty)),
                lot_id=quant.lot_id,
            )
            for quant, loc in rows
        ]

    async def adjust_inventory(
        self, db: AsyncSession, tenant_id: int, product_id: int, location_id: int, qty: Decimal, reason: Optional[str] = None
    ) -> StockMove:
        # Get current stock
        quant_result = await db.execute(
            select(StockQuant).where(
                StockQuant.product_id == product_id,
                StockQuant.location_id == location_id,
                StockQuant.tenant_id == tenant_id,
            )
        )
        quant = quant_result.scalar_one_or_none()
        current_qty = Decimal(str(quant.quantity)) if quant else Decimal("0")
        adjustment = qty - current_qty

        move_type = StockMoveType.adjustment
        if adjustment >= 0:
            source_loc = None
            dest_loc = location_id
            move_qty = adjustment
        else:
            source_loc = location_id
            dest_loc = None
            move_qty = abs(adjustment)

        move = StockMove(
            tenant_id=tenant_id,
            product_id=product_id,
            source_location_id=source_loc,
            dest_location_id=dest_loc,
            quantity=move_qty,
            state=StockMoveState.draft,
            move_type=move_type,
            notes=reason or "Inventory adjustment",
            name=f"ADJ/{product_id}/{location_id}",
        )
        db.add(move)
        await db.flush()
        return await self.do_stock_move(db, tenant_id, move.id)


inventory_service = InventoryService()
