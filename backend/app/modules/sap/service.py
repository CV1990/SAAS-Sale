"""
SAP integration service layer.

Orchestrates connectors and sync logic, exposing clean methods
for routes and Celery tasks to call.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .connector import SAPODataConnector, SAPConnectionError, get_sap_connector
from .models import SAPMapping, SAPSyncLog, SyncEntityType, SyncStatus
from .schemas import (
    SAPConnectionTestResponse,
    SAPMappingRead,
    SAPSyncLogRead,
    SyncResult,
    SyncTriggerRequest,
    SyncTriggerResponse,
)
from .sync import SAPSyncService


class SAPService:
    def __init__(self, db: AsyncSession, tenant_id: int) -> None:
        self.db = db
        self.tenant_id = tenant_id
        self._sync_svc = SAPSyncService(db, tenant_id)

    # ------------------------------------------------------------------
    # Connection test
    # ------------------------------------------------------------------

    async def test_connection(self) -> SAPConnectionTestResponse:
        from app.core.config import settings

        connector = get_sap_connector()
        start = time.perf_counter()
        try:
            async with connector as sap:
                # Try fetching one record to verify connectivity
                await sap.list("business_partners", top=1)
            elapsed_ms = (time.perf_counter() - start) * 1000
            return SAPConnectionTestResponse(
                connected=True,
                base_url=settings.SAP_BASE_URL,
                sap_client=settings.SAP_CLIENT,
                response_time_ms=round(elapsed_ms, 2),
            )
        except SAPConnectionError as exc:
            return SAPConnectionTestResponse(
                connected=False,
                base_url=settings.SAP_BASE_URL,
                sap_client=settings.SAP_CLIENT,
                error=str(exc),
            )

    # ------------------------------------------------------------------
    # Manual sync trigger
    # ------------------------------------------------------------------

    async def trigger_sync(self, request: SyncTriggerRequest) -> SyncTriggerResponse:
        results: List[SyncResult] = []
        connector = get_sap_connector()

        async with connector as sap:
            for entity_type in request.entity_types:
                if entity_type == SyncEntityType.BUSINESS_PARTNER:
                    result = await self._sync_svc.sync_business_partners(
                        connector=sap,
                        full_sync=request.full_sync,
                        extra_filter=request.sap_filter,
                    )
                elif entity_type == SyncEntityType.MATERIAL:
                    result = await self._sync_svc.sync_materials(
                        connector=sap,
                        full_sync=request.full_sync,
                        extra_filter=request.sap_filter,
                    )
                elif entity_type == SyncEntityType.SALES_ORDER:
                    result = await self._sync_svc.sync_sales_orders(
                        connector=sap,
                        full_sync=request.full_sync,
                        extra_filter=request.sap_filter,
                    )
                elif entity_type == SyncEntityType.STOCK:
                    result = await self._sync_svc.sync_stock(
                        connector=sap,
                        full_sync=request.full_sync,
                    )
                else:
                    # Other entity types: log as skipped
                    result = SyncResult(
                        entity_type=entity_type,
                        status=SyncStatus.PARTIAL,
                        records_fetched=0,
                        records_created=0,
                        records_updated=0,
                        records_skipped=0,
                        records_failed=0,
                        error_summary=f"Sync for {entity_type} not yet implemented",
                        duration_seconds=0.0,
                    )
                results.append(result)

        total_created = sum(r.records_created for r in results)
        total_updated = sum(r.records_updated for r in results)
        total_failed = sum(r.records_failed for r in results)

        return SyncTriggerResponse(
            tenant_id=self.tenant_id,
            triggered_at=datetime.now(timezone.utc),
            results=results,
            total_created=total_created,
            total_updated=total_updated,
            total_failed=total_failed,
        )

    # ------------------------------------------------------------------
    # Sync history / logs
    # ------------------------------------------------------------------

    async def list_sync_logs(
        self,
        entity_type: Optional[SyncEntityType] = None,
        limit: int = 50,
    ) -> List[SAPSyncLogRead]:
        q = (
            select(SAPSyncLog)
            .where(SAPSyncLog.tenant_id == self.tenant_id)
            .order_by(SAPSyncLog.started_at.desc())
            .limit(limit)
        )
        if entity_type:
            q = q.where(SAPSyncLog.entity_type == entity_type)
        result = await self.db.execute(q)
        logs = result.scalars().all()
        return [SAPSyncLogRead.model_validate(log) for log in logs]

    async def get_sync_log(self, log_id: int) -> Optional[SAPSyncLogRead]:
        q = select(SAPSyncLog).where(
            SAPSyncLog.id == log_id,
            SAPSyncLog.tenant_id == self.tenant_id,
        )
        result = await self.db.execute(q)
        log = result.scalar_one_or_none()
        return SAPSyncLogRead.model_validate(log) if log else None

    # ------------------------------------------------------------------
    # Mapping management
    # ------------------------------------------------------------------

    async def list_mappings(
        self,
        entity_type: Optional[SyncEntityType] = None,
        limit: int = 100,
    ) -> List[SAPMappingRead]:
        q = (
            select(SAPMapping)
            .where(SAPMapping.tenant_id == self.tenant_id)
            .limit(limit)
        )
        if entity_type:
            q = q.where(SAPMapping.entity_type == entity_type)
        result = await self.db.execute(q)
        mappings = result.scalars().all()
        return [SAPMappingRead.model_validate(m) for m in mappings]

    async def get_mapping_by_sap_id(
        self,
        entity_type: SyncEntityType,
        sap_id: str,
    ) -> Optional[SAPMappingRead]:
        q = select(SAPMapping).where(
            SAPMapping.tenant_id == self.tenant_id,
            SAPMapping.entity_type == entity_type,
            SAPMapping.sap_id == sap_id,
        )
        result = await self.db.execute(q)
        mapping = result.scalar_one_or_none()
        return SAPMappingRead.model_validate(mapping) if mapping else None

    async def delete_mapping(self, mapping_id: int) -> bool:
        q = select(SAPMapping).where(
            SAPMapping.id == mapping_id,
            SAPMapping.tenant_id == self.tenant_id,
        )
        result = await self.db.execute(q)
        mapping = result.scalar_one_or_none()
        if not mapping:
            return False
        await self.db.delete(mapping)
        await self.db.commit()
        return True

    # ------------------------------------------------------------------
    # Raw SAP data passthrough (for admin / debugging)
    # ------------------------------------------------------------------

    async def fetch_raw_business_partners(
        self,
        top: int = 10,
        filters: Optional[str] = None,
    ) -> list:
        async with get_sap_connector() as sap:
            return await sap.get_business_partners(top=top)

    async def fetch_raw_sales_orders(
        self,
        top: int = 10,
        filters: Optional[str] = None,
    ) -> list:
        async with get_sap_connector() as sap:
            return await sap.get_sales_orders(top=top)

    async def fetch_raw_stock(
        self,
        material: Optional[str] = None,
        plant: Optional[str] = None,
    ) -> list:
        async with get_sap_connector() as sap:
            return await sap.get_stock(material=material, plant=plant)
