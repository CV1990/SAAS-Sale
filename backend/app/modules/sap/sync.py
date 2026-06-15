"""
SAP sync service.

Handles delta and full sync of:
  - BusinessPartner  -> local Customer
  - Material         -> local Product
  - SalesOrder       -> local SalesOrder
  - Stock            -> local product stock levels
  - GL Accounts      -> local chart of accounts

Field mapping is defined per entity in dedicated mapper functions.
Delta sync uses the ETag / LastChangeDateTime approach.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from .connector import SAPODataConnector
from .models import SAPMapping, SAPSyncLog, SyncDirection, SyncEntityType, SyncStatus
from .schemas import SyncResult

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Field mapping helpers
# ---------------------------------------------------------------------------


def map_business_partner_to_customer(bp: Dict) -> Dict:
    """
    Map SAP BusinessPartner (API_BUSINESS_PARTNER) fields to local Customer schema.
    """
    address = {}
    addr_results = bp.get("to_BusinessPartnerAddress", {})
    if isinstance(addr_results, dict):
        results = addr_results.get("results", [])
        if results:
            address = results[0]

    return {
        "sap_id": bp.get("BusinessPartner", ""),
        "name": bp.get("BusinessPartnerFullName") or bp.get("OrganizationBPName1") or "",
        "email": bp.get("EMailAddress") or address.get("DefaultEmailAddress") or "",
        "phone": bp.get("PhoneNumber") or address.get("DefaultMobilePhoneNumber") or "",
        "tax_id": bp.get("TaxNumber1") or bp.get("TaxNumber2") or "",
        "customer_type": "b2b" if bp.get("BusinessPartnerType") == "1" else "b2c",
        "country": address.get("Country") or bp.get("Country") or "",
        "city": address.get("CityName") or "",
        "state": address.get("Region") or "",
        "postal_code": address.get("PostalCode") or "",
        "address_line1": address.get("StreetName") or "",
        "currency": bp.get("TransactionCurrency") or "USD",
        "credit_limit": float(bp.get("CreditLimit") or 0),
        "payment_terms": bp.get("CustomerPaymentTerms") or "",
        "is_active": bp.get("IsMarkedForDeletion") != "X",
    }


def map_material_to_product(mat: Dict) -> Dict:
    """
    Map SAP Material (API_PRODUCT_SRV) fields to local Product schema.
    Handles material master with plant extension.
    """
    plant_data = {}
    plant_results = mat.get("to_Plant", {})
    if isinstance(plant_results, dict):
        results = plant_results.get("results", [])
        if results:
            plant_data = results[0]

    description = ""
    desc_results = mat.get("to_Description", {})
    if isinstance(desc_results, dict):
        for d in desc_results.get("results", []):
            if d.get("Language") == "EN":
                description = d.get("ProductDescription") or ""
                break

    return {
        "sap_id": mat.get("Material") or mat.get("Product") or "",
        "name": description or mat.get("Material") or "",
        "sku": mat.get("Material") or mat.get("Product") or "",
        "description": description,
        "unit_of_measure": mat.get("BaseUnit") or "EA",
        "gross_weight": float(mat.get("GrossWeight") or 0),
        "net_weight": float(mat.get("NetWeight") or 0),
        "weight_unit": mat.get("WeightUnit") or "KG",
        "product_group": mat.get("ProductGroup") or "",
        "material_type": mat.get("MaterialType") or mat.get("ProductType") or "",
        "division": mat.get("Division") or "",
        "price": float(plant_data.get("StandardPrice") or mat.get("StandardPrice") or 0),
        "is_active": mat.get("IsMarkedForDeletion") != "X",
    }


def map_sales_order_to_local(so: Dict) -> Dict:
    """
    Map SAP SalesOrder (API_SALES_ORDER_SRV) fields to local SalesOrder schema.
    """
    items = []
    item_results = so.get("to_Item", {})
    if isinstance(item_results, dict):
        for item in item_results.get("results", []):
            items.append({
                "sap_item_number": item.get("SalesOrderItem"),
                "product_sap_id": item.get("Material"),
                "qty": float(item.get("RequestedQuantity") or 0),
                "unit_price": float(item.get("NetAmount") or 0),
                "currency": item.get("TransactionCurrency") or "USD",
                "plant": item.get("Plant") or "",
            })

    return {
        "sap_id": so.get("SalesOrder", ""),
        "sap_order_type": so.get("SalesOrderType") or "",
        "customer_sap_id": so.get("SoldToParty") or "",
        "order_date": so.get("CreationDate") or "",
        "delivery_date": so.get("RequestedDeliveryDate") or "",
        "currency": so.get("TransactionCurrency") or "USD",
        "total_amount": float(so.get("TotalNetAmount") or 0),
        "delivery_status": so.get("OverallDeliveryStatus") or "",
        "billing_status": so.get("OverallBillingStatus") or "",
        "items": items,
    }


def _payload_hash(payload: Dict) -> str:
    """Compute a deterministic SHA256 hash of a dict (for change detection)."""
    serialized = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode()).hexdigest()


# ---------------------------------------------------------------------------
# Main sync service
# ---------------------------------------------------------------------------


class SAPSyncService:
    """
    Orchestrates delta and full sync between SAP S/4HANA and local database.

    Each entity type sync:
    1. Queries SAP OData (optionally with LastChangeDateTime filter for delta)
    2. Checks local SAPMapping for existing records
    3. Calls back-referenced local service to upsert
    4. Writes SAPSyncLog
    """

    def __init__(self, db: AsyncSession, tenant_id: int) -> None:
        self.db = db
        self.tenant_id = tenant_id

    # ------------------------------------------------------------------
    # Public entry points
    # ------------------------------------------------------------------

    async def sync_business_partners(
        self,
        connector: SAPODataConnector,
        full_sync: bool = False,
        extra_filter: Optional[str] = None,
    ) -> SyncResult:
        return await self._sync_entity(
            connector=connector,
            entity_type=SyncEntityType.BUSINESS_PARTNER,
            endpoint="business_partners",
            mapper=map_business_partner_to_customer,
            sap_id_field="BusinessPartner",
            full_sync=full_sync,
            extra_filter=extra_filter,
            expand="to_BusinessPartnerAddress",
        )

    async def sync_materials(
        self,
        connector: SAPODataConnector,
        full_sync: bool = False,
        extra_filter: Optional[str] = None,
    ) -> SyncResult:
        return await self._sync_entity(
            connector=connector,
            entity_type=SyncEntityType.MATERIAL,
            endpoint="business_partners",  # placeholder — swap for material endpoint
            mapper=map_material_to_product,
            sap_id_field="Material",
            full_sync=full_sync,
            extra_filter=extra_filter,
        )

    async def sync_sales_orders(
        self,
        connector: SAPODataConnector,
        full_sync: bool = False,
        extra_filter: Optional[str] = None,
    ) -> SyncResult:
        return await self._sync_entity(
            connector=connector,
            entity_type=SyncEntityType.SALES_ORDER,
            endpoint="sales_orders",
            mapper=map_sales_order_to_local,
            sap_id_field="SalesOrder",
            full_sync=full_sync,
            extra_filter=extra_filter,
            expand="to_Item",
        )

    async def sync_stock(
        self,
        connector: SAPODataConnector,
        full_sync: bool = False,
    ) -> SyncResult:
        return await self._sync_entity(
            connector=connector,
            entity_type=SyncEntityType.STOCK,
            endpoint="stock",
            mapper=lambda s: {
                "sap_id": f"{s.get('Material')}_{s.get('Plant')}_{s.get('StorageLocation')}",
                "material": s.get("Material"),
                "plant": s.get("Plant"),
                "storage_location": s.get("StorageLocation"),
                "qty": float(s.get("MatlWrhsStkQtyInMatlBaseUnit") or 0),
                "unit": s.get("MaterialBaseUnit") or "EA",
            },
            sap_id_field="_computed_",  # handled in mapper via sap_id key
            full_sync=full_sync,
        )

    # ------------------------------------------------------------------
    # Internal generic sync loop
    # ------------------------------------------------------------------

    async def _sync_entity(
        self,
        connector: SAPODataConnector,
        entity_type: SyncEntityType,
        endpoint: str,
        mapper: Any,
        sap_id_field: str,
        full_sync: bool = False,
        extra_filter: Optional[str] = None,
        expand: Optional[str] = None,
    ) -> SyncResult:
        log = SAPSyncLog(
            tenant_id=self.tenant_id,
            entity_type=entity_type,
            direction=SyncDirection.SAP_TO_LOCAL,
            status=SyncStatus.RUNNING,
            triggered_by="service",
        )
        self.db.add(log)
        await self.db.flush()

        start = datetime.now(timezone.utc)
        fetched = created = updated = skipped = failed = 0
        errors: List[Dict] = []

        try:
            last_token = None if full_sync else await self._get_last_token(entity_type)

            page_size = 200
            skip = 0
            while True:
                records = await connector.list(
                    endpoint_key=endpoint,
                    top=page_size,
                    skip=skip,
                    updated_since=last_token,
                    filters=extra_filter,
                    expand=expand,
                )
                if not records:
                    break
                fetched += len(records)

                for record in records:
                    sap_id = record.get(sap_id_field) or mapper(record).get("sap_id", "")
                    try:
                        mapped = mapper(record)
                        payload_hash = _payload_hash(mapped)

                        existing_mapping = await self._get_mapping(entity_type, sap_id)

                        if existing_mapping:
                            if existing_mapping.sync_hash == payload_hash:
                                skipped += 1
                                continue
                            # Update local record
                            await self._update_local(entity_type, existing_mapping.local_id, mapped)
                            await self._update_mapping(existing_mapping, payload_hash)
                            updated += 1
                        else:
                            # Create local record
                            local_id = await self._create_local(entity_type, mapped)
                            if local_id:
                                await self._create_mapping(entity_type, sap_id, local_id, payload_hash)
                                created += 1
                            else:
                                skipped += 1
                    except Exception as exc:
                        logger.error(f"Error processing SAP {entity_type} {sap_id}: {exc}")
                        failed += 1
                        errors.append({"sap_id": sap_id, "error": str(exc)})

                if len(records) < page_size:
                    break
                skip += page_size

            # Update log to success
            now = datetime.now(timezone.utc)
            log.status = SyncStatus.SUCCESS if not failed else SyncStatus.PARTIAL
            log.finished_at = now
            log.records_fetched = fetched
            log.records_created = created
            log.records_updated = updated
            log.records_skipped = skipped
            log.records_failed = failed
            log.last_sync_token = now.isoformat()
            if errors:
                log.error_details = errors
                log.error_summary = f"{failed} records failed"

            await self.db.commit()

        except Exception as exc:
            logger.error(f"SAP sync failed for {entity_type}: {exc}", exc_info=True)
            log.status = SyncStatus.FAILED
            log.finished_at = datetime.now(timezone.utc)
            log.error_summary = str(exc)
            await self.db.commit()

        duration = (datetime.now(timezone.utc) - start).total_seconds()
        return SyncResult(
            entity_type=entity_type,
            status=log.status,
            records_fetched=fetched,
            records_created=created,
            records_updated=updated,
            records_skipped=skipped,
            records_failed=failed,
            error_summary=log.error_summary,
            duration_seconds=round(duration, 2),
        )

    # ------------------------------------------------------------------
    # Mapping helpers
    # ------------------------------------------------------------------

    async def _get_mapping(self, entity_type: SyncEntityType, sap_id: str) -> Optional[SAPMapping]:
        q = select(SAPMapping).where(
            SAPMapping.tenant_id == self.tenant_id,
            SAPMapping.entity_type == entity_type,
            SAPMapping.sap_id == sap_id,
        )
        result = await self.db.execute(q)
        return result.scalar_one_or_none()

    async def _create_mapping(
        self,
        entity_type: SyncEntityType,
        sap_id: str,
        local_id: int,
        payload_hash: str,
    ) -> None:
        self.db.add(SAPMapping(
            tenant_id=self.tenant_id,
            entity_type=entity_type,
            sap_id=sap_id,
            local_id=local_id,
            sync_hash=payload_hash,
            last_synced_at=datetime.now(timezone.utc),
        ))
        await self.db.flush()

    async def _update_mapping(self, mapping: SAPMapping, payload_hash: str) -> None:
        mapping.sync_hash = payload_hash
        mapping.last_synced_at = datetime.now(timezone.utc)
        await self.db.flush()

    async def _get_last_token(self, entity_type: SyncEntityType) -> Optional[str]:
        """Retrieve the last sync token from the most recent successful log entry."""
        q = (
            select(SAPSyncLog.last_sync_token)
            .where(
                SAPSyncLog.tenant_id == self.tenant_id,
                SAPSyncLog.entity_type == entity_type,
                SAPSyncLog.status == SyncStatus.SUCCESS,
            )
            .order_by(SAPSyncLog.finished_at.desc())
            .limit(1)
        )
        result = await self.db.execute(q)
        return result.scalar_one_or_none()

    # ------------------------------------------------------------------
    # Local record creation / update stubs
    # These are thin stubs that would call the respective module services.
    # In a full implementation they import and call CustomerService,
    # ProductService, SalesOrderService etc.
    # ------------------------------------------------------------------

    async def _create_local(self, entity_type: SyncEntityType, data: Dict) -> Optional[int]:
        """
        Create a local record for the given entity type.
        Returns the new local primary key, or None if creation was skipped.
        """
        logger.info(f"[SAP Sync] CREATE {entity_type}: {data.get('sap_id', 'unknown')}")
        # TODO: call the appropriate local service
        # Example:
        #   if entity_type == SyncEntityType.BUSINESS_PARTNER:
        #       customer = await CustomerService(self.db).create_from_sap(data)
        #       return customer.id
        return None  # placeholder until services are wired

    async def _update_local(self, entity_type: SyncEntityType, local_id: int, data: Dict) -> None:
        """Update a local record for the given entity type."""
        logger.info(f"[SAP Sync] UPDATE {entity_type} local_id={local_id}: {data.get('sap_id', 'unknown')}")
        # TODO: call the appropriate local service
        # Example:
        #   if entity_type == SyncEntityType.BUSINESS_PARTNER:
        #       await CustomerService(self.db).update_from_sap(local_id, data)
