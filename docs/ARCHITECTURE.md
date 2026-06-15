# Architecture Documentation — SaaS ERP + CRM Platform

## Executive Summary

This platform is a multi-tenant SAAS application delivering full CRM and ERP capabilities with two key differentiators over existing solutions like Odoo:

1. **Advanced Promotions Engine** — A sophisticated rule-based engine supporting unlimited combinations of conditions (regions, customer segments, products, dates, channels, and 14 more) with AND/OR logic, multiple discount types, and priority-based conflict resolution.
2. **SAP 4HANA Integration** — Bidirectional sync with SAP S/4HANA (cloud OData or on-premise RFC), channeling SAP master data into a local PostgreSQL database for unified reporting and operations.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Internet / Users                        │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTPS
                    ┌──────▼──────┐
                    │    Nginx    │  SSL termination, rate limiting,
                    │  (Reverse   │  gzip, security headers
                    │   Proxy)    │
                    └──────┬──────┘
              ┌────────────┴────────────┐
              │                         │
       ┌──────▼──────┐          ┌───────▼──────┐
       │   Frontend   │          │   Backend    │
       │  React + TS  │          │   FastAPI    │
       │   (Vite)     │          │   (Python)   │
       │   Port 3000  │          │   Port 8000  │
       └─────────────┘          └──────┬───────┘
                                       │
              ┌───────────────┬─────────┴────────────┐
              │               │                      │
       ┌──────▼──────┐ ┌──────▼──────┐      ┌───────▼──────┐
       │ PostgreSQL  │ │    Redis     │      │  SAP 4HANA   │
       │  (Primary   │ │  (Cache +   │      │  (OData REST │
       │   Store)    │ │   Celery    │      │   or RFC)    │
       │  Port 5432  │ │   Broker)   │      │              │
       └─────────────┘ │  Port 6379  │      └──────────────┘
                       └──────┬──────┘
                              │
              ┌───────────────┴───────────────┐
              │                               │
       ┌──────▼──────┐               ┌────────▼─────┐
       │   Celery    │               │  Celery Beat │
       │   Workers   │               │  (Scheduler) │
       │  (4 queues) │               │              │
       └─────────────┘               └──────────────┘
```

---

## Technology Stack

| Layer | Technology | Rationale |
|---|---|---|
| Backend API | FastAPI (Python 3.12) | Async-first, automatic OpenAPI docs, excellent typing support |
| ORM | SQLAlchemy 2.0 (async) | Mature, powerful, async support, Alembic migrations |
| Database | PostgreSQL 16 | ACID compliance, JSONB support, excellent performance |
| Cache / Queue | Redis 7 | Fast in-memory store, Pub/Sub, Celery broker |
| Task Queue | Celery | Distributed task processing, beat scheduler |
| Frontend | React 18 + TypeScript | Component reuse, strong typing, large ecosystem |
| Build Tool | Vite | Fast HMR, optimized builds |
| State | Zustand | Lightweight, no boilerplate |
| UI | Tailwind CSS + Radix UI | Utility-first, accessible primitives |
| Container | Docker + Docker Compose | Reproducible environments |
| Cloud | AWS (ECS Fargate + RDS + ElastiCache) | Managed services, auto-scaling |

---

## Module Descriptions

### Authentication & Multi-Tenancy
- JWT-based authentication (access + refresh tokens)
- Role-based access control (admin, manager, sales, accountant, hr, viewer)
- Tenant isolation: every database record has `tenant_id`; all queries filter by it
- Single database, multiple schemas approach (no database-per-tenant overhead)

### CRM Module
Manages the customer acquisition lifecycle:
- **Contacts** — People and organizations with region/type/source tracking
- **Leads** — Potential deals with probability scoring and stage tracking
- **Pipeline** — Customizable stages with Kanban view
- **Activities** — Calls, emails, meetings, tasks linked to contacts/leads

### ERP — Accounting
- Chart of Accounts (hierarchical)
- Double-entry journal entries
- Invoice management (AR/AP)
- Tax configuration

### ERP — HR
- Organizational hierarchy (departments)
- Employee lifecycle management
- Payroll calculation and approval
- Leave management and attendance tracking

### ERP — Purchase
- Supplier management
- Purchase orders with approval workflow
- Goods receipt and matching

### Inventory
- Product catalog with categories and attributes
- Multi-warehouse support with location hierarchy
- Stock moves and real-time quantity tracking (StockQuant)
- Lot/batch tracking with expiry dates
- Low stock alerts via reorder points

### Sales
- Customer segmentation (B2B/B2C, VIP/Regular/New/At-Risk)
- Sales orders with full lifecycle (Draft → Confirmed → Picking → Shipped → Delivered)
- Price lists per customer/region
- Shipment tracking

### Promotions Engine (Unique Feature)
See [PROMOTIONS_ENGINE.md](PROMOTIONS_ENGINE.md) for the full technical deep-dive.

Key capabilities:
- **19 condition types** — region, customer segment, product, order value, date/time, channel, first order, loyalty points, and more
- **AND/OR logic** — conditions in the same group = AND; different groups = OR
- **7 discount types** — percentage, fixed amount, fixed price, Buy X Get Y, tiered, free product, free shipping
- **5 discount scopes** — entire order, specific products/categories, cheapest/most expensive item
- **Priority + combinability** — higher priority wins; combinable promos stack
- **Usage limits** — per-promotion and per-customer limits
- **Simulation endpoint** — test without applying

### SAP 4HANA Integration
See [SAP_INTEGRATION.md](SAP_INTEGRATION.md) for the full technical guide.

Key capabilities:
- **Dual connection modes** — OData REST (S/4HANA Cloud) or RFC/BAPI (on-premise)
- **Delta sync** — only pulls changes since last sync using ETags and timestamps
- **Field mapping** — SAP BusinessPartner → Customer, Material → Product, SalesOrder → SalesOrder
- **Sync audit log** — every sync run is logged with record counts and error details
- **ID mapping table** — maintains the link between SAP IDs and local IDs
- **Celery-powered** — syncs run automatically on a schedule (stock: 5min, full: 15min)

---

## Database Architecture

### Multi-Tenancy
Every table has a `tenant_id` column with a foreign key to the `tenants` table. All service-layer queries include `WHERE tenant_id = ?` to ensure complete data isolation between tenants.

### Key Tables
```
tenants (id, name, slug, plan, max_users)
  └── users (id, tenant_id, email, role, ...)
  └── contacts (id, tenant_id, name, type, region, ...)
  └── leads (id, tenant_id, contact_id, stage, value, ...)
  └── customers (id, tenant_id, name, segment, type, ...)
  └── products (id, tenant_id, sku, name, price, ...)
  └── warehouses (id, tenant_id, name, region, ...)
  └── sales_orders (id, tenant_id, customer_id, state, total, ...)
      └── sales_order_lines (id, order_id, product_id, qty, promotion_id, ...)
  └── promotions (id, tenant_id, name, type, status, priority, ...)
      └── promotion_conditions (id, promotion_id, condition_group, type, operator, value)
      └── promotion_discounts (id, promotion_id, discount_type, value, tiers, ...)
      └── promotion_regions (id, promotion_id, region_type, region_code)
      └── promotion_applications (id, promotion_id, order_id, discount_amount, ...)
  └── sap_sync_logs (id, entity_type, records_processed, ...)
  └── sap_mappings (id, sap_entity_type, sap_id, local_id, ...)
```

---

## Security Design

- **Authentication**: JWT access tokens (30min) + refresh tokens (7 days)
- **Transport**: HTTPS only in production; HSTS header enforced
- **Input validation**: Pydantic v2 validates all inputs at the API boundary
- **SQL injection**: Prevented by SQLAlchemy parameterized queries
- **CORS**: Explicit allow-list of origins per environment
- **Rate limiting**: Nginx rate limits `/api/` at 10 req/s (burst 20)
- **Secrets**: Environment variables only; never committed to git
- **Container**: Non-root user in Docker; read-only filesystem where possible

---

## Scalability Design

- **Stateless API**: FastAPI instances are stateless → horizontal scaling
- **Async I/O**: All DB operations are async (asyncpg) → high concurrency per instance
- **Background work**: Celery workers handle SAP syncs, notifications, reports asynchronously
- **Database pooling**: SQLAlchemy pool_size=10, max_overflow=20 per backend instance
- **Read replicas**: DATABASE_URL can be split into write/read URLs for read scaling
- **AWS**: ECS auto-scaling + RDS Multi-AZ for production HA
