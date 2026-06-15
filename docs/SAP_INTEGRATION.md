# SAP 4HANA Integration Guide

## Architecture Overview

The SAAS ERP+CRM Platform integrates bi-directionally with SAP S/4HANA using the SAP OData REST API as the primary connection mode. A legacy RFC/BAPI fallback is available for on-premise systems that do not expose OData services.

Integration is asynchronous by design: all sync operations run as Celery tasks, ensuring the main API remains responsive even when SAP is slow or temporarily unavailable.

```
┌────────────────────────────────────────────────────────────────┐
│                        Platform Layer                          │
│                                                                │
│  FastAPI POST /sales-orders  ──▶  Celery Task (outbound sync) │
│                                          │                     │
│  Celery Beat (polling)  ◀──────────────  │                     │
│         │                                ▼                     │
│         ▼                     SAPClient.post() / .get()        │
│   Ingest & upsert                        │                     │
└──────────────────────────────────────────┼─────────────────────┘
                                           │
                                    HTTPS (OData)
                                           │
                                           ▼
                          ┌────────────────────────────┐
                          │      SAP S/4HANA           │
                          │  OData Services (REST)     │
                          │  Port 443 (44300 on-prem)  │
                          └────────────────────────────┘
```

---

## Connection Modes

### Mode 1: OData REST API (Recommended)

The platform connects to SAP using standard OData v2/v4 REST services exposed by SAP Gateway. This mode works with:
- SAP S/4HANA Cloud
- SAP S/4HANA On-Premise (with SAP Gateway enabled)
- SAP Business Technology Platform (BTP)

**Configuration:**
```
SAP_USE_REST_API=true
SAP_BASE_URL=https://your-sap-host:44300/sap/opu/odata/sap
SAP_USER=RFC_USER
SAP_PASSWORD=your_sap_password
SAP_CLIENT=100
```

Authentication uses HTTP Basic Auth with an RFC-authorized user. For production, we recommend using OAuth 2.0 Client Credentials (SAP BTP identity provider).

### Mode 2: RFC / BAPI (Legacy Fallback)

For older SAP ECC systems or scenarios where OData is unavailable, the platform supports RFC calls via the `pyrfc` library (requires SAP NetWeaver RFC SDK).

**Configuration:**
```
SAP_USE_REST_API=false
SAP_HOST=your-sap-host
SAP_SYSTEM_ID=PRD
SAP_CLIENT=100
SAP_USER=RFC_USER
SAP_PASSWORD=your_sap_password
```

RFC mode requires the SAP host to be network-accessible from the backend containers and the `pyrfc` Python package with the NW RFC SDK installed in the Docker image.

---

## Supported Entities

| Platform Entity    | SAP Object            | SAP OData Service                          | Sync Direction     |
|--------------------|-----------------------|--------------------------------------------|--------------------|
| Customer (Company) | Business Partner (BP) | `API_BUSINESS_PARTNER`                     | Bidirectional      |
| Product            | Material Master       | `API_PRODUCT_SRV`                          | Inbound (SAP→App)  |
| Product Category   | Material Group        | `API_PRODUCTGROUP_SRV`                     | Inbound            |
| Inventory Level    | Material Stock        | `API_MATERIAL_STOCK_SRV`                   | Inbound            |
| Sales Order        | Sales Order (VA01)    | `API_SALES_ORDER_SRV`                      | Outbound (App→SAP) |
| Sales Order Line   | Sales Order Item      | `API_SALES_ORDER_SRV` (nested)             | Outbound           |
| Purchase Order     | Purchase Order (ME21N)| `API_PURCHASEORDER_SRV`                    | Inbound            |
| Supplier           | Business Partner (BP) | `API_BUSINESS_PARTNER` (role: Supplier)    | Inbound            |
| Invoice (view)     | Billing Document      | `API_BILLING_DOCUMENT_SRV`                 | Inbound (read-only)|
| Cost Center        | Cost Center           | `API_COSTCENTER_SRV`                       | Inbound (read-only)|
| GL Account         | G/L Account           | `API_GLACCOUNTINCHARTOFACCOUNTS_SRV`       | Inbound (read-only)|

---

## Field Mappings

### Business Partner → Platform Customer/Company

| SAP Field (BusinessPartner) | Platform Field (Company) | Notes                                    |
|-----------------------------|--------------------------|------------------------------------------|
| `BusinessPartner`           | `sap_bp_id`              | SAP BP number (external ID)              |
| `BusinessPartnerFullName`   | `name`                   | —                                        |
| `BusinessPartnerType`       | `bp_type`                | `1`=Person, `2`=Organization             |
| `SearchTerm1`               | `short_name`             | —                                        |
| `to_BusinessPartnerAddress` | `addresses[]`            | Expanded navigation property             |
| `AddressID`                 | `address.sap_address_id` | —                                        |
| `StreetName`                | `address.street`         | —                                        |
| `HouseNumber`               | `address.house_number`   | —                                        |
| `PostalCode`                | `address.postal_code`    | —                                        |
| `CityName`                  | `address.city`           | —                                        |
| `Country`                   | `address.country_code`   | ISO 3166-1 alpha-2                       |
| `to_Customer.CustomerGroup` | `customer_group`         | Used for promotions segment conditions   |

### Material → Platform Product

| SAP Field (Product)         | Platform Field (Product) | Notes                                    |
|-----------------------------|--------------------------|------------------------------------------|
| `Product`                   | `sku`                    | SAP material number = platform SKU       |
| `ProductType`               | `product_type`           | FERT=Finished, HALB=Semi-finished, etc.  |
| `ProductDescription`        | `name`                   | From `to_Description` (language filter)  |
| `BaseUnit`                  | `unit_of_measure`        | EA, KG, L, etc.                          |
| `MaterialGroup`             | `category.sap_id`        | Mapped to platform category              |
| `GrossWeight`               | `weight_gross`           | —                                        |
| `WeightUnit`                | `weight_unit`            | —                                        |
| `to_SalesDelivery.PriceUnit`| `sales_unit`             | —                                        |

### Sales Order — Platform → SAP

| Platform Field (SalesOrder) | SAP Field (SalesOrder)  | Notes                                    |
|-----------------------------|-------------------------|------------------------------------------|
| `id` (UUID)                 | `YourReference`         | Platform order ID stored as reference    |
| `customer.sap_bp_id`        | `SoldToParty`           | SAP BP number                            |
| `order_date`                | `SalesOrderDate`        | ISO 8601 date                            |
| `delivery_date_requested`   | `RequestedDeliveryDate` | —                                        |
| `sales_channel`             | `DistributionChannel`   | Mapped via config                        |
| `division`                  | `Division`              | Mapped via config                        |
| `sales_org`                 | `SalesOrganization`     | From tenant config                       |
| Lines: `product.sku`        | `Material`              | —                                        |
| Lines: `quantity`           | `RequestedQuantity`     | —                                        |
| Lines: `unit_price`         | `NetAmount`             | Before discounts                         |
| Lines: `discount_pct`       | Condition `K007`        | Percentage discount condition type       |

---

## Sync Strategy

### Outbound (Platform → SAP)

Triggered immediately after a transaction commits via SQLAlchemy `after_commit` event hook:

1. Model triggers `sap_sync_required` signal
2. Celery task `sync_entity_to_sap.delay(entity_type, entity_id)` is enqueued
3. Task reads the entity, maps fields, calls SAP OData API
4. On success: updates `entity.sap_id`, `entity.sap_last_synced_at`
5. On failure: logs to `sap_sync_log` with error, schedules retry with backoff

**Retry schedule:**
- Attempt 1: immediate
- Attempt 2: 60 seconds
- Attempt 3: 5 minutes
- Attempt 4: 30 minutes
- Attempt 5: 2 hours
- After 5 failures: move to dead-letter, send alert email

### Inbound (SAP → Platform)

Celery Beat periodic tasks poll SAP at configurable intervals:

| Entity           | Poll Interval | SAP Filter                                  |
|------------------|---------------|---------------------------------------------|
| Products         | 1 hour        | `ChangedOnDate ge <last_sync_date>`         |
| Stock Levels     | 15 minutes    | All materials in configured plants          |
| Business Partners| 1 hour        | `LastChangeDateTime ge <last_sync_datetime>`|
| Purchase Orders  | 30 minutes    | `CreationDate ge <last_sync_date>`          |
| Billing Docs     | 2 hours       | `BillingDocumentDate ge <last_sync_date>`   |

Delta sync uses OData `$filter` with `ChangedOnDate` or `LastChangeDateTime` to fetch only modified records since the last successful sync.

The `sap_sync_log` table stores the last successful sync timestamp per entity type per direction.

---

## Setup Steps

### 1. Create RFC User in SAP

In SAP, create a system user with the following authorizations:

```
Authorization Object: S_RFC
  RFC_TYPE: FUGR
  RFC_NAME: /IWFND/*, /IWBEP/*, SYST

Authorization Object: S_ICF
  ICF_FIELD: SERVICE
  ICF_VALUE: /sap/opu/odata/*
```

For OData access, assign role `SAP_GATEWAY_BASIC_AUTH` and the relevant OData service roles.

### 2. Configure Environment Variables

Copy `.env.example` to `.env.local` and fill in:

```bash
SAP_HOST=your-sap-host.example.com
SAP_CLIENT=100
SAP_USER=RFC_USER
SAP_PASSWORD=your_secure_password
SAP_SYSTEM_ID=PRD
SAP_USE_REST_API=true
SAP_BASE_URL=https://your-sap-host.example.com:44300/sap/opu/odata/sap
```

### 3. Enable SAP Gateway Services

In SAP transaction `/IWFND/MAINT_SERVICE`, activate these services:
- `API_BUSINESS_PARTNER`
- `API_PRODUCT_SRV`
- `API_SALES_ORDER_SRV`
- `API_PURCHASEORDER_SRV`
- `API_MATERIAL_STOCK_SRV`
- `API_BILLING_DOCUMENT_SRV`

### 4. Test Connectivity

```bash
# Test from backend container
docker compose exec backend python -c "
from app.integrations.sap.client import SAPClient
import asyncio

async def test():
    client = SAPClient()
    result = await client.get('API_BUSINESS_PARTNER/A_BusinessPartner', params={'\$top': '1'})
    print('Connection OK:', result)

asyncio.run(test())
"
```

### 5. Run Initial Full Sync

```bash
# Trigger full sync of all entities from SAP
docker compose exec backend python -m app.scripts.sap_full_sync
```

This script syncs products, business partners, and purchase orders in dependency order.

---

## Error Handling

### SAP Error Response Mapping

| SAP HTTP Status | SAP Error Type    | Platform Action                              |
|-----------------|-------------------|----------------------------------------------|
| 400             | Bad Request       | Log error, raise `SAPValidationError`, no retry |
| 401             | Unauthorized      | Alert ops team, halt all sync tasks          |
| 403             | Forbidden         | Log error, check authorization, no retry      |
| 404             | Not Found         | Clear `entity.sap_id`, trigger re-create     |
| 409             | Conflict          | Fetch current SAP state, apply 3-way merge   |
| 422             | Unprocessable     | Log detailed SAP error message, no retry     |
| 429             | Rate Limited      | Wait `Retry-After` seconds, then retry       |
| 500             | SAP Internal Error| Retry with exponential backoff               |
| 503             | Unavailable       | Retry with exponential backoff               |

### SAP Error Message Parsing

SAP OData returns errors in XML or JSON format. The `SAPClient` normalizes these:

```json
{
  "sap_error_code": "CX_SY_CONVERSION_NO_NUMBER",
  "sap_message": "Cannot convert '999XYZ' to a number",
  "sap_target": "SalesOrderItem/RequestedQuantity",
  "platform_entity": "sales_order_line",
  "platform_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6"
}
```

---

## Monitoring

### SAP Sync Dashboard (Celery Flower)

Access at `http://localhost:5555` in dev mode. Look for task queues:
- `sap_outbound` — outbound sync tasks
- `sap_inbound` — polling tasks

### SAP Sync Log Table

Query for recent sync failures:

```sql
SELECT
    entity_type,
    sync_direction,
    error_message,
    retry_count,
    created_at
FROM sap_sync_log
WHERE status = 'FAILED'
  AND created_at > NOW() - INTERVAL '24 hours'
ORDER BY created_at DESC;
```

### CloudWatch Alarms

In production, CloudWatch alarms fire when:
- SAP outbound task failure rate exceeds 5% in 15 minutes
- Any SAP sync task reaches retry attempt 4
- SAP client authentication fails (401/403)

---

## Extending the Integration

### Adding a New SAP Entity

1. **Create the Pydantic schema** in `backend/app/integrations/sap/schemas/`:
   ```python
   # backend/app/integrations/sap/schemas/material_document.py
   class SAPMaterialDocument(BaseModel):
       MaterialDocument: str
       MaterialDocumentYear: str
       Material: str
       Quantity: Decimal
       # ...
   ```

2. **Add the field mapping** in `backend/app/integrations/sap/mappers/`:
   ```python
   def map_sap_material_doc_to_platform(sap_doc: SAPMaterialDocument) -> GoodsReceipt:
       return GoodsReceipt(
           sap_material_doc_id=sap_doc.MaterialDocument,
           product_sku=sap_doc.Material,
           quantity=sap_doc.Quantity,
       )
   ```

3. **Create a Celery task** in `backend/app/tasks/sap_tasks.py`:
   ```python
   @celery_app.task(bind=True, max_retries=5, queue='sap_inbound')
   def sync_material_documents_from_sap(self):
       # ... polling logic
   ```

4. **Register the Beat schedule** in `backend/app/celery_app.py`:
   ```python
   'sync-material-docs': {
       'task': 'app.tasks.sap_tasks.sync_material_documents_from_sap',
       'schedule': crontab(minute='*/30'),
   },
   ```

5. **Add tests** in `backend/tests/integrations/test_sap_material_document.py`
