"""
SQLAlchemy models for SAP sync tracking.
"""
from __future__ import annotations

import enum

from sqlalchemy import Column, DateTime, Enum as SAEnum, Integer, JSON, Numeric, String, Text, func

from app.core.database import Base


class SyncDirection(str, enum.Enum):
    SAP_TO_LOCAL = "sap_to_local"
    LOCAL_TO_SAP = "local_to_sap"
    BIDIRECTIONAL = "bidirectional"


class SyncStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class SyncEntityType(str, enum.Enum):
    BUSINESS_PARTNER = "business_partner"
    MATERIAL = "material"
    SALES_ORDER = "sales_order"
    PURCHASE_ORDER = "purchase_order"
    STOCK = "stock"
    GL_ACCOUNT = "gl_account"
    MATERIAL_DOCUMENT = "material_document"


class SAPSyncLog(Base):
    """Records each sync run — when it ran, what it touched, errors."""

    __tablename__ = "sap_sync_logs"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, nullable=False, index=True)
    entity_type = Column(SAEnum(SyncEntityType), nullable=False, index=True)
    direction = Column(SAEnum(SyncDirection), nullable=False, default=SyncDirection.SAP_TO_LOCAL)
    status = Column(SAEnum(SyncStatus), nullable=False, default=SyncStatus.PENDING)
    started_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    records_fetched = Column(Integer, default=0, nullable=False)
    records_created = Column(Integer, default=0, nullable=False)
    records_updated = Column(Integer, default=0, nullable=False)
    records_skipped = Column(Integer, default=0, nullable=False)
    records_failed = Column(Integer, default=0, nullable=False)
    last_sync_token = Column(String(255), nullable=True)   # ETag / timestamp for delta
    error_summary = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)            # [{sap_id, error}, ...]
    triggered_by = Column(String(50), nullable=True)       # "celery_beat" / "manual" / "webhook"


class SAPMapping(Base):
    """
    Bi-directional ID mapping between SAP objects and local records.
    Used for upsert logic during delta syncs.
    """

    __tablename__ = "sap_mappings"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, nullable=False, index=True)
    entity_type = Column(SAEnum(SyncEntityType), nullable=False, index=True)
    sap_id = Column(String(255), nullable=False, index=True)   # SAP primary key (e.g. BusinessPartner number)
    local_id = Column(Integer, nullable=False, index=True)     # local table PK
    sap_etag = Column(String(255), nullable=True)              # last known ETag
    last_synced_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    sync_hash = Column(String(64), nullable=True)              # SHA256 of last SAP payload for change detection
