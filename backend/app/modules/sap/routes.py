"""
SAP 4/HANA integration API routes.
"""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from .models import SyncEntityType
from .schemas import (
    SAPConnectionTestResponse,
    SAPMappingRead,
    SAPSyncLogRead,
    SyncTriggerRequest,
    SyncTriggerResponse,
)
from .service import SAPService

router = APIRouter(prefix="/sap", tags=["SAP Integration"])


# ---------------------------------------------------------------------------
# Dependencies
# ---------------------------------------------------------------------------


async def get_tenant_id(
    tenant_id: int = Query(..., description="Tenant ID"),
) -> int:
    return tenant_id


def get_service(
    db: AsyncSession = Depends(get_db),
    tenant_id: int = Depends(get_tenant_id),
) -> SAPService:
    return SAPService(db, tenant_id)


# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------


@router.get(
    "/connection/test",
    response_model=SAPConnectionTestResponse,
    summary="Test SAP 4/HANA connectivity",
)
async def test_connection(
    service: SAPService = Depends(get_service),
) -> SAPConnectionTestResponse:
    """Ping the configured SAP system and report connection health."""
    return await service.test_connection()


# ---------------------------------------------------------------------------
# Manual sync trigger
# ---------------------------------------------------------------------------


@router.post(
    "/sync",
    response_model=SyncTriggerResponse,
    summary="Trigger a manual SAP sync for one or more entity types",
)
async def trigger_sync(
    request: SyncTriggerRequest,
    service: SAPService = Depends(get_service),
) -> SyncTriggerResponse:
    """
    Kick off a delta (or full) sync from SAP to the local database.

    - `entity_types`: which entity types to sync (defaults to all)
    - `full_sync`: if true, ignores the last sync token and re-processes all SAP records
    - `sap_filter`: optional additional OData `$filter` expression
    """
    return await service.trigger_sync(request)


# ---------------------------------------------------------------------------
# Sync logs
# ---------------------------------------------------------------------------


@router.get(
    "/sync/logs",
    response_model=List[SAPSyncLogRead],
    summary="List SAP sync run history",
)
async def list_sync_logs(
    entity_type: Optional[SyncEntityType] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    service: SAPService = Depends(get_service),
) -> List[SAPSyncLogRead]:
    return await service.list_sync_logs(entity_type=entity_type, limit=limit)


@router.get(
    "/sync/logs/{log_id}",
    response_model=SAPSyncLogRead,
    summary="Get a single sync log entry",
)
async def get_sync_log(
    log_id: int,
    service: SAPService = Depends(get_service),
) -> SAPSyncLogRead:
    log = await service.get_sync_log(log_id)
    if not log:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sync log not found")
    return log


# ---------------------------------------------------------------------------
# ID Mappings
# ---------------------------------------------------------------------------


@router.get(
    "/mappings",
    response_model=List[SAPMappingRead],
    summary="List SAP <-> local ID mappings",
)
async def list_mappings(
    entity_type: Optional[SyncEntityType] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    service: SAPService = Depends(get_service),
) -> List[SAPMappingRead]:
    return await service.list_mappings(entity_type=entity_type, limit=limit)


@router.get(
    "/mappings/lookup",
    response_model=SAPMappingRead,
    summary="Look up a local record by SAP ID",
)
async def lookup_mapping(
    entity_type: SyncEntityType = Query(...),
    sap_id: str = Query(...),
    service: SAPService = Depends(get_service),
) -> SAPMappingRead:
    mapping = await service.get_mapping_by_sap_id(entity_type, sap_id)
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No mapping found for SAP {entity_type} '{sap_id}'",
        )
    return mapping


@router.delete(
    "/mappings/{mapping_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a SAP<->local mapping (forces re-create on next sync)",
)
async def delete_mapping(
    mapping_id: int,
    service: SAPService = Depends(get_service),
) -> None:
    deleted = await service.delete_mapping(mapping_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mapping not found")


# ---------------------------------------------------------------------------
# Raw SAP data passthrough (admin / debugging)
# ---------------------------------------------------------------------------


@router.get(
    "/raw/business-partners",
    summary="Fetch raw Business Partner records from SAP (debug)",
)
async def raw_business_partners(
    top: int = Query(10, ge=1, le=200),
    filters: Optional[str] = Query(None),
    service: SAPService = Depends(get_service),
) -> list:
    try:
        return await service.fetch_raw_business_partners(top=top, filters=filters)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"SAP error: {exc}",
        )


@router.get(
    "/raw/sales-orders",
    summary="Fetch raw Sales Order records from SAP (debug)",
)
async def raw_sales_orders(
    top: int = Query(10, ge=1, le=200),
    service: SAPService = Depends(get_service),
) -> list:
    try:
        return await service.fetch_raw_sales_orders(top=top)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"SAP error: {exc}",
        )


@router.get(
    "/raw/stock",
    summary="Fetch stock levels from SAP (debug)",
)
async def raw_stock(
    material: Optional[str] = Query(None),
    plant: Optional[str] = Query(None),
    service: SAPService = Depends(get_service),
) -> list:
    try:
        return await service.fetch_raw_stock(material=material, plant=plant)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"SAP error: {exc}",
        )
