# SaaS ERP + CRM Platform

A full-featured, multi-tenant SAAS ERP and CRM platform built from scratch with modern technologies. Equivalent in scope to Odoo, with two unique advantages:

1. **Advanced Promotions Engine** — Complex promotional campaigns with 19 condition types, AND/OR logic, 7 discount types, and conflict resolution. No other open-source ERP has this level of promotion configurability.
2. **SAP 4HANA Integration** — Native sync with SAP S/4HANA (OData REST or RFC), channeling SAP data into PostgreSQL for unified operations.

## Quick Start

```bash
git clone <repo-url> && cd SAAS-Sale
cp .env.example .env.local
make up-local
make migrate
```

Open **http://localhost** in your browser.

API docs: **http://localhost:8000/api/docs**

## Key Features

### CRM
- Contact and lead management with pipeline stages
- Kanban board view for opportunities
- Activity tracking (calls, emails, meetings, tasks)
- Lead scoring and probability tracking

### ERP
- **Accounting**: Chart of accounts, journal entries, invoices (AR/AP), tax configuration
- **HR**: Employee management, payroll, leave requests, attendance tracking
- **Purchase**: Supplier management, purchase orders, goods receipts

### Inventory
- Multi-warehouse product management
- Real-time stock tracking with location hierarchy
- Stock moves, lot/batch tracking, expiry dates
- Low stock alerts and reorder points

### Sales
- Customer segmentation (B2B/B2C, VIP/Regular/New/At-Risk)
- Full order lifecycle (Draft → Delivered)
- Price lists per customer or region
- Shipment tracking

### Promotions Engine (Unique)
Create promotions with any combination of:
- **Geographic**: Country, region, sales territory
- **Customer**: Segment (VIP/Regular), type (B2B/B2C), tags, loyalty points, first order
- **Product**: Specific products, categories, product tags
- **Order**: Minimum value, minimum quantity
- **Time**: Date range, day of week, time of day
- **Channel**: Online, phone, field, POS, payment method

Discount types: Percentage, Fixed Amount, Fixed Price, Buy X Get Y, Tiered, Free Product

### SAP 4HANA Integration
- Sync Business Partners, Materials, Sales Orders, Stock levels
- Delta sync every 15 minutes, full sync nightly
- Complete audit trail of every sync operation

## Architecture

```
Nginx → FastAPI Backend → PostgreSQL
              ↓
           Redis → Celery Workers
              ↓
        SAP 4HANA (OData/RFC)
```

Frontend: React 18 + TypeScript + Tailwind CSS + Vite

## Project Structure

```
SAAS-Sale/
├── backend/          # FastAPI Python backend
│   ├── app/
│   │   ├── core/     # Config, DB, security, dependencies
│   │   ├── modules/  # Feature modules (CRM, ERP, Inventory, Sales, Promotions, SAP)
│   │   └── workers/  # Celery tasks
│   └── migrations/   # Alembic DB migrations
├── frontend/         # React TypeScript frontend
├── nginx/            # Nginx reverse proxy config
├── aws/              # AWS deployment files
├── docs/             # Documentation
├── docker-compose.yml
├── docker-compose.dev.yml
├── docker-compose.prod.yml
├── Makefile
└── .env.example
```

## Environments

| Command | Environment |
|---|---|
| `make up-local` | Local (all in Docker, hot reload) |
| `make up-dev` | Dev (with PgAdmin + Flower monitoring) |
| `make deploy-dev` | Deploy to dev AWS |
| `make deploy-prod` | Deploy to prod AWS |

## Documentation

- [Architecture](docs/ARCHITECTURE.md) — System design, tech stack, module descriptions
- [Promotions Engine](docs/PROMOTIONS_ENGINE.md) — Condition types, discount types, examples
- [SAP Integration](docs/SAP_INTEGRATION.md) — Connection setup, sync strategy, field mapping
- [Deployment](docs/DEPLOYMENT.md) — Local setup, AWS deployment, environment variables

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 async |
| Database | PostgreSQL 16 |
| Cache/Queue | Redis 7 + Celery |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| Container | Docker + Docker Compose |
| Cloud | AWS ECS Fargate + RDS + ElastiCache |
