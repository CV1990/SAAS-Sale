"""
Pydantic schemas for SAP integration API.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from .models import SyncDirection, SyncEntityType, SyncStatus


# ---------------------------------------------------------------------------
# Sync log schemas
# ---------------------------------------------------------------------------


class SAPSyncLogRead(BaseModel):
    id: int
    tenant_id: int
    entity_type: SyncEntityType
    direction: SyncDirection
    status: SyncStatus
    started_at: datetime
    finished_at: Optional[datetime]
    records_fetched: int
    records_created: int
    records_updated: int
    records_skipped: int
    records_failed: int
    last_sync_token: Optional[str]
    error_summary: Optional[str]
    triggered_by: Optional[str]

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Mapping schemas
# ---------------------------------------------------------------------------


class SAPMappingRead(BaseModel):
    id: int
    tenant_id: int
    entity_type: SyncEntityType
    sap_id: str
    local_id: int
    sap_etag: Optional[str]
    last_synced_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Sync trigger request / response
# ---------------------------------------------------------------------------


class SyncTriggerRequest(BaseModel):
    entity_types: List[SyncEntityType] = Field(
        default_factory=lambda: list(SyncEntityType),
        description="Entity types to sync. Defaults to all.",
    )
    full_sync: bool = Field(
        default=False,
        description="If True, ignore last sync token and re-sync all records.",
    )
    sap_filter: Optional[str] = Field(
        None,
        description="Additional OData $filter expression appended to the sync query.",
    )


class SyncResult(BaseModel):
    entity_type: SyncEntityType
    status: SyncStatus
    records_fetched: int
    records_created: int
    records_updated: int
    records_skipped: int
    records_failed: int
    error_summary: Optional[str] = None
    duration_seconds: float


class SyncTriggerResponse(BaseModel):
    tenant_id: int
    triggered_at: datetime
    results: List[SyncResult]
    total_created: int
    total_updated: int
    total_failed: int


# ---------------------------------------------------------------------------
# SAP raw entity passthrough schemas (for the /raw endpoint)
# ---------------------------------------------------------------------------


class SAPBusinessPartnerRaw(BaseModel):
    """Minimal subset of SAP BusinessPartner for display purposes."""
    BusinessPartner: str
    BusinessPartnerFullName: Optional[str] = None
    BusinessPartnerType: Optional[str] = None
    BusinessPartnerGrouping: Optional[str] = None
    SearchTerm1: Optional[str] = None
    SearchTerm2: Optional[str] = None
    to_BusinessPartnerAddress: Optional[Dict[str, Any]] = None


class SAPSalesOrderRaw(BaseModel):
    SalesOrder: str
    SalesOrderType: Optional[str] = None
    SoldToParty: Optional[str] = None
    TotalNetAmount: Optional[float] = None
    TransactionCurrency: Optional[str] = None
    CreationDate: Optional[str] = None
    RequestedDeliveryDate: Optional[str] = None
    OverallDeliveryStatus: Optional[str] = None
    OverallBillingStatus: Optional[str] = None


class SAPMaterialStockRaw(BaseModel):
    Material: str
    Plant: Optional[str] = None
    StorageLocation: Optional[str] = None
    MatlWrhsStkQtyInMatlBaseUnit: Optional[float] = None
    MaterialBaseUnit: Optional[str] = None


# ---------------------------------------------------------------------------
# Connection test
# ---------------------------------------------------------------------------


class SAPConnectionTestResponse(BaseModel):
    connected: bool
    base_url: str
    sap_client: str
    error: Optional[str] = None
    response_time_ms: Optional[float] = None
