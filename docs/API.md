# API Reference — SAAS ERP+CRM Platform

## Base URL and Versioning

```
Development:  http://localhost:8000/api/v1
Local (Nginx): http://localhost:80/api/v1
Production:   https://erp.yourdomain.com/api/v1
```

All endpoints are prefixed with `/api/v1/`. Breaking changes introduce a new version (`/api/v2/`). Deprecated versions are announced 6 months before removal.

Interactive docs (Swagger UI): `http://localhost:8000/docs`
ReDoc: `http://localhost:8000/redoc`
OpenAPI JSON: `http://localhost:8000/openapi.json`

---

## Authentication

All API endpoints require a valid JWT access token except:
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/health`

### Login

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "your-password"
}
```

**Response 200:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 1800,
  "user": {
    "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "email": "user@example.com",
    "full_name": "Jane Smith",
    "roles": ["MANAGER"],
    "tenant_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
  }
}
```

**Error 401:**
```json
{
  "detail": "Invalid email or password",
  "error_code": "INVALID_CREDENTIALS"
}
```

### Using the Token

Include the access token in all subsequent requests:
```http
Authorization: Bearer <access_token>
```

### Refresh Access Token

```http
POST /api/v1/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response 200:** Same as login response with new tokens.

### Logout

```http
POST /api/v1/auth/logout
Authorization: Bearer <access_token>
```

Invalidates both the access and refresh token.

---

## Standard Error Response Format

All errors follow this structure:

```json
{
  "detail": "Human-readable error message",
  "error_code": "ERROR_CODE_CONSTANT",
  "errors": [
    {
      "field": "email",
      "message": "Invalid email format",
      "type": "value_error"
    }
  ],
  "request_id": "req_550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2025-01-15T10:30:00Z"
}
```

**Common error codes:**

| HTTP Status | Error Code                | Description                            |
|-------------|---------------------------|----------------------------------------|
| 400         | `VALIDATION_ERROR`        | Request body/params failed validation  |
| 401         | `INVALID_CREDENTIALS`     | Wrong email or password                |
| 401         | `TOKEN_EXPIRED`           | JWT access token has expired           |
| 401         | `TOKEN_INVALID`           | Malformed or tampered JWT              |
| 403         | `FORBIDDEN`               | User lacks required permission         |
| 404         | `NOT_FOUND`               | Resource does not exist                |
| 409         | `CONFLICT`                | Resource already exists (duplicate)    |
| 422         | `UNPROCESSABLE_ENTITY`    | Valid syntax but semantic error        |
| 429         | `RATE_LIMIT_EXCEEDED`     | Too many requests                      |
| 500         | `INTERNAL_ERROR`          | Unexpected server error                |
| 503         | `SAP_UNAVAILABLE`         | SAP integration endpoint is down       |

---

## Pagination

All list endpoints accept:
- `page` (int, default: 1)
- `page_size` (int, default: 25, max: 100)
- `sort_by` (str, field name)
- `sort_dir` (`asc` or `desc`, default: `desc`)

All list responses return:
```json
{
  "items": [...],
  "total": 1234,
  "page": 1,
  "page_size": 25,
  "pages": 50,
  "has_next": true,
  "has_prev": false
}
```

---

## Rate Limiting

- **Default:** 10 requests/second per IP (enforced by Nginx in production)
- **Burst:** 20 requests allowed before throttling kicks in
- **Auth endpoints:** 5 requests/minute per IP
- **SAP sync trigger:** 1 request/minute per tenant

Rate limit headers are returned on every response:
```http
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 8
X-RateLimit-Reset: 1705316400
```

---

## Endpoint Reference

### Health

```http
GET /health
```

Returns service health. Does not require authentication.

**Response 200:**
```json
{
  "status": "ok",
  "version": "1.0.0",
  "environment": "prod",
  "services": {
    "database": "ok",
    "redis": "ok",
    "celery": "ok"
  },
  "timestamp": "2025-01-15T10:30:00Z"
}
```

---

### Authentication

| Method | Path                        | Description           |
|--------|-----------------------------|-----------------------|
| POST   | `/auth/login`               | Login and get tokens  |
| POST   | `/auth/refresh`             | Refresh access token  |
| POST   | `/auth/logout`              | Logout (invalidate)   |
| GET    | `/auth/me`                  | Get current user info |
| PUT    | `/auth/me`                  | Update current user   |
| POST   | `/auth/change-password`     | Change password       |
| POST   | `/auth/forgot-password`     | Send reset email      |
| POST   | `/auth/reset-password`      | Reset password        |

---

### Tenants (Super Admin only)

| Method | Path                   | Description              |
|--------|------------------------|--------------------------|
| GET    | `/tenants/`            | List all tenants         |
| POST   | `/tenants/`            | Create new tenant        |
| GET    | `/tenants/{id}`        | Get tenant details       |
| PUT    | `/tenants/{id}`        | Update tenant            |
| DELETE | `/tenants/{id}`        | Deactivate tenant        |

---

### Users & Roles

| Method | Path                        | Description                |
|--------|-----------------------------|----------------------------|
| GET    | `/users/`                   | List users (tenant-scoped) |
| POST   | `/users/`                   | Create user                |
| GET    | `/users/{id}`               | Get user                   |
| PUT    | `/users/{id}`               | Update user                |
| DELETE | `/users/{id}`               | Deactivate user            |
| GET    | `/users/{id}/roles`         | Get user's roles           |
| POST   | `/users/{id}/roles`         | Assign role to user        |
| DELETE | `/users/{id}/roles/{role}`  | Remove role from user      |
| GET    | `/roles/`                   | List available roles       |

---

### CRM — Contacts

| Method | Path                          | Description             |
|--------|-------------------------------|-------------------------|
| GET    | `/contacts/`                  | List contacts           |
| POST   | `/contacts/`                  | Create contact          |
| GET    | `/contacts/{id}`              | Get contact             |
| PUT    | `/contacts/{id}`              | Full update             |
| PATCH  | `/contacts/{id}`              | Partial update          |
| DELETE | `/contacts/{id}`              | Delete contact          |
| GET    | `/contacts/{id}/activities`   | Get contact activities  |
| POST   | `/contacts/{id}/activities`   | Log activity            |
| GET    | `/contacts/search`            | Full-text search        |

**Create Contact Request:**
```json
{
  "first_name": "Jane",
  "last_name": "Smith",
  "email": "jane.smith@example.com",
  "phone": "+1-555-0100",
  "company_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "job_title": "VP of Operations",
  "segment": "VIP",
  "extra_data": {
    "linkedin": "https://linkedin.com/in/janesmith",
    "preferred_contact_method": "email"
  }
}
```

**Response 201:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "tenant_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "first_name": "Jane",
  "last_name": "Smith",
  "full_name": "Jane Smith",
  "email": "jane.smith@example.com",
  "phone": "+1-555-0100",
  "company": {
    "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "name": "Acme Corporation"
  },
  "job_title": "VP of Operations",
  "segment": "VIP",
  "lead_score": 0,
  "extra_data": {},
  "created_at": "2025-01-15T10:30:00Z",
  "updated_at": "2025-01-15T10:30:00Z",
  "created_by_id": "abc12345-5717-4562-b3fc-2c963f66afa6"
}
```

---

### CRM — Leads

| Method | Path                         | Description                   |
|--------|------------------------------|-------------------------------|
| GET    | `/leads/`                    | List leads                    |
| POST   | `/leads/`                    | Create lead                   |
| GET    | `/leads/{id}`                | Get lead                      |
| PUT    | `/leads/{id}`                | Update lead                   |
| PATCH  | `/leads/{id}`                | Partial update                |
| DELETE | `/leads/{id}`                | Delete lead                   |
| POST   | `/leads/{id}/convert`        | Convert lead to opportunity   |
| POST   | `/leads/{id}/assign`         | Assign lead to user           |
| POST   | `/leads/import`              | Bulk import leads (CSV)       |

**Lead Statuses:** `NEW`, `CONTACTED`, `QUALIFIED`, `DISQUALIFIED`, `CONVERTED`

**Lead Sources:** `WEB_FORM`, `COLD_CALL`, `EMAIL_CAMPAIGN`, `REFERRAL`, `SOCIAL_MEDIA`, `TRADE_SHOW`, `IMPORT`, `MANUAL`

---

### CRM — Opportunities

| Method | Path                              | Description                     |
|--------|-----------------------------------|---------------------------------|
| GET    | `/opportunities/`                 | List opportunities              |
| POST   | `/opportunities/`                 | Create opportunity              |
| GET    | `/opportunities/{id}`             | Get opportunity                 |
| PUT    | `/opportunities/{id}`             | Update opportunity              |
| PATCH  | `/opportunities/{id}/stage`       | Move to new pipeline stage      |
| DELETE | `/opportunities/{id}`             | Delete opportunity              |
| POST   | `/opportunities/{id}/won`         | Mark as won (creates SO)        |
| POST   | `/opportunities/{id}/lost`        | Mark as lost                    |
| GET    | `/opportunities/{id}/activities`  | List activities                 |
| POST   | `/opportunities/{id}/activities`  | Log activity                    |
| GET    | `/pipeline/summary`               | Pipeline KPI summary            |

**Pipeline Stages:** `PROSPECTING`, `QUALIFICATION`, `NEEDS_ANALYSIS`, `PROPOSAL`, `NEGOTIATION`, `CLOSED_WON`, `CLOSED_LOST`

---

### ERP — Products

| Method | Path                         | Description               |
|--------|------------------------------|---------------------------|
| GET    | `/products/`                 | List products             |
| POST   | `/products/`                 | Create product            |
| GET    | `/products/{id}`             | Get product               |
| PUT    | `/products/{id}`             | Update product            |
| DELETE | `/products/{id}`             | Deactivate product        |
| GET    | `/products/{id}/stock`       | Get stock levels          |
| GET    | `/products/categories/`      | List categories           |
| POST   | `/products/categories/`      | Create category           |

---

### ERP — Inventory

| Method | Path                              | Description                       |
|--------|-----------------------------------|-----------------------------------|
| GET    | `/inventory/`                     | List stock levels                 |
| GET    | `/inventory/{product_id}`         | Get stock for product             |
| POST   | `/inventory/adjust`               | Manual stock adjustment           |
| GET    | `/inventory/alerts`               | Get low-stock alerts              |
| GET    | `/warehouses/`                    | List warehouses                   |
| POST   | `/warehouses/`                    | Create warehouse                  |
| GET    | `/warehouses/{id}/stock`          | Get all stock at warehouse        |

---

### Sales Orders

| Method | Path                                | Description                       |
|--------|-------------------------------------|-----------------------------------|
| GET    | `/sales-orders/`                    | List sales orders                 |
| POST   | `/sales-orders/`                    | Create sales order                |
| GET    | `/sales-orders/{id}`                | Get sales order with lines        |
| PUT    | `/sales-orders/{id}`                | Update sales order (DRAFT only)   |
| PATCH  | `/sales-orders/{id}/confirm`        | Confirm order (DRAFT→CONFIRMED)   |
| PATCH  | `/sales-orders/{id}/cancel`         | Cancel order                      |
| GET    | `/sales-orders/{id}/lines`          | Get order lines                   |
| POST   | `/sales-orders/{id}/lines`          | Add line to order                 |
| PUT    | `/sales-orders/{id}/lines/{line_id}`| Update order line                 |
| DELETE `/sales-orders/{id}/lines/{line_id}`| Remove line               |
| POST   | `/sales-orders/{id}/apply-promotions` | Recalculate promotions          |
| POST   | `/sales-orders/{id}/sync-sap`       | Trigger SAP sync manually         |

**Create Sales Order Request:**
```json
{
  "customer_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "opportunity_id": "550e8400-e29b-41d4-a716-446655440000",
  "delivery_date_requested": "2025-02-15",
  "notes": "Priority order — customer is VIP",
  "coupon_code": "SAVE10",
  "lines": [
    {
      "product_id": "abc12345-1234-5678-abcd-123456789abc",
      "quantity": 50,
      "unit_price": 29.99
    },
    {
      "product_id": "def67890-1234-5678-abcd-123456789def",
      "quantity": 10,
      "unit_price": 149.00
    }
  ]
}
```

**Response 201:**
```json
{
  "id": "order-uuid",
  "order_number": "SO-2025-00042",
  "status": "DRAFT",
  "customer": { "id": "...", "name": "Acme Corp" },
  "lines": [
    {
      "id": "line-uuid-1",
      "product": { "id": "...", "name": "Widget A", "sku": "WGT-001" },
      "quantity": 50,
      "unit_price": 29.99,
      "discount_amount": 5.00,
      "line_total": 1494.50,
      "applied_promotions": ["BULK_DISCOUNT_10"]
    }
  ],
  "subtotal": 2483.50,
  "total_discount": 50.00,
  "total": 2433.50,
  "applied_promotions": [
    {
      "promotion_id": "promo-uuid",
      "promotion_name": "VIP Customer 10% Off",
      "discount_amount": 50.00
    }
  ],
  "sap_order_id": null,
  "sap_last_synced_at": null,
  "created_at": "2025-01-15T10:30:00Z"
}
```

---

### Promotions

| Method | Path                                  | Description                         |
|--------|---------------------------------------|-------------------------------------|
| GET    | `/promotions/`                        | List promotions                     |
| POST   | `/promotions/`                        | Create promotion                    |
| GET    | `/promotions/{id}`                    | Get promotion detail                |
| PUT    | `/promotions/{id}`                    | Update promotion                    |
| DELETE | `/promotions/{id}`                    | Delete promotion                    |
| PATCH  | `/promotions/{id}/activate`           | Activate promotion                  |
| PATCH  | `/promotions/{id}/deactivate`         | Deactivate promotion                |
| POST   | `/promotions/simulate`                | Simulate promotions against a cart  |
| GET    | `/promotions/{id}/usage`              | Get usage statistics                |

**Create Promotion Request:**
```json
{
  "name": "VIP Customers — 15% Off Orders Over $1000",
  "description": "Applied automatically to VIP segment customers",
  "priority": 10,
  "conflict_resolution": "BEST_DISCOUNT",
  "active_from": "2025-01-01T00:00:00Z",
  "active_until": "2025-12-31T23:59:59Z",
  "max_uses_total": 500,
  "max_uses_per_customer": 3,
  "condition_tree": {
    "operator": "AND",
    "conditions": [
      {
        "condition_type": "ORDER_TOTAL_MIN",
        "value": 1000
      },
      {
        "condition_type": "CUSTOMER_SEGMENT",
        "value": "VIP"
      }
    ]
  },
  "discount_actions": [
    {
      "action_type": "PERCENTAGE_ORDER",
      "value": 15
    }
  ]
}
```

**Simulate Promotions:**
```json
POST /api/v1/promotions/simulate

{
  "customer_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "coupon_code": "SAVE10",
  "lines": [
    { "product_id": "abc123", "quantity": 50, "unit_price": 29.99 }
  ]
}
```

**Simulation Response:**
```json
{
  "subtotal": 1499.50,
  "applicable_promotions": [
    {
      "promotion_id": "promo-uuid",
      "promotion_name": "VIP 15% Off",
      "conditions_met": true,
      "discount_amount": 224.93,
      "discount_type": "PERCENTAGE_ORDER",
      "applied": true,
      "reason": "Selected by BEST_DISCOUNT conflict resolution"
    },
    {
      "promotion_id": "promo-uuid-2",
      "promotion_name": "Bulk Buy 10% Off",
      "conditions_met": true,
      "discount_amount": 149.95,
      "discount_type": "PERCENTAGE_ORDER",
      "applied": false,
      "reason": "Not applied — BEST_DISCOUNT selected a higher-value promotion"
    }
  ],
  "total_discount": 224.93,
  "total": 1274.57
}
```

---

### SAP Integration

| Method | Path                               | Description                           |
|--------|------------------------------------|---------------------------------------|
| GET    | `/sap/sync-log`                    | View SAP sync log entries             |
| POST   | `/sap/sync/products`               | Trigger product sync from SAP         |
| POST   | `/sap/sync/customers`              | Trigger customer sync from SAP        |
| POST   | `/sap/sync/stock`                  | Trigger stock sync from SAP           |
| GET    | `/sap/status`                      | SAP connectivity status               |
| POST   | `/sap/retry-failed`                | Retry all failed sync tasks           |

---

### Notifications

| Method | Path                          | Description                        |
|--------|-------------------------------|------------------------------------|
| GET    | `/notifications/`             | Get current user's notifications   |
| PATCH  | `/notifications/{id}/read`    | Mark notification as read          |
| POST   | `/notifications/mark-all-read`| Mark all as read                   |
| GET    | `/notifications/unread-count` | Get unread count                   |

---

## WebSocket Events

Connect to: `ws://localhost:8000/ws/notifications?token=<access_token>`

The server pushes events in this format:
```json
{
  "event": "notification.new",
  "data": {
    "id": "notif-uuid",
    "type": "ORDER_CONFIRMED",
    "title": "Order Confirmed",
    "message": "Sales Order SO-2025-00042 has been confirmed.",
    "entity_type": "sales_order",
    "entity_id": "order-uuid",
    "created_at": "2025-01-15T10:30:00Z"
  }
}
```

**Event Types:**
- `notification.new` — New notification for the user
- `lead.assigned` — A lead was assigned to the user
- `opportunity.stage_changed` — Opportunity moved in pipeline
- `order.confirmed` — Sales order confirmed
- `order.shipped` — Order shipped
- `stock.low_alert` — Product stock below threshold
- `sap_sync.failed` — A SAP sync task failed
- `promotion.applied` — Promotion was applied to an order

**Sending ping:**
```json
{ "type": "ping" }
```

**Server pong:**
```json
{ "type": "pong", "timestamp": "2025-01-15T10:30:00Z" }
```

---

## Reports (Async)

Reports are generated asynchronously and delivered via S3 pre-signed URL.

| Method | Path                               | Description                         |
|--------|------------------------------------|-------------------------------------|
| POST   | `/reports/sales-summary`           | Generate sales summary report       |
| POST   | `/reports/crm-pipeline`            | Generate CRM pipeline report        |
| POST   | `/reports/inventory`               | Generate inventory status report    |
| POST   | `/reports/promotion-performance`   | Generate promotion analytics report |
| GET    | `/reports/{job_id}/status`         | Check report generation status      |
| GET    | `/reports/{job_id}/download`       | Get pre-signed download URL         |

**Report Request:**
```json
{
  "date_from": "2025-01-01",
  "date_to": "2025-01-31",
  "format": "xlsx",
  "filters": {
    "sales_rep_ids": ["user-uuid-1", "user-uuid-2"],
    "include_cancelled": false
  }
}
```

**Report Status Response:**
```json
{
  "job_id": "report-job-uuid",
  "status": "COMPLETED",
  "progress_pct": 100,
  "download_url": "https://s3.amazonaws.com/...",
  "download_url_expires_at": "2025-01-15T11:30:00Z",
  "created_at": "2025-01-15T10:30:00Z",
  "completed_at": "2025-01-15T10:30:45Z"
}
```

---

## cURL Examples

### Login
```bash
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"changeme"}' | jq .
```

### List Contacts
```bash
TOKEN="your-jwt-token-here"
curl -s http://localhost:8000/api/v1/contacts/?page=1&page_size=10 \
  -H "Authorization: Bearer $TOKEN" | jq .
```

### Create a Sales Order
```bash
curl -s -X POST http://localhost:8000/api/v1/sales-orders/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "lines": [
      {"product_id": "abc12345", "quantity": 10, "unit_price": 99.99}
    ]
  }' | jq .
```

### Simulate Promotions
```bash
curl -s -X POST http://localhost:8000/api/v1/promotions/simulate \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "lines": [{"product_id": "abc12345", "quantity": 10, "unit_price": 99.99}]
  }' | jq .
```

### Trigger SAP Stock Sync
```bash
curl -s -X POST http://localhost:8000/api/v1/sap/sync/stock \
  -H "Authorization: Bearer $TOKEN" | jq .
```
