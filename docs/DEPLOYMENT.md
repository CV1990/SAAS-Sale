# Deployment Guide

## Prerequisites

- Docker 24+ and Docker Compose v2
- Make
- AWS CLI v2 (for cloud deployments)
- Node.js 20+ (only if running frontend outside Docker)

---

## Local Development Setup

### 1. Clone and configure

```bash
git clone <repo-url>
cd SAAS-Sale
cp .env.example .env.local
```

Edit `.env.local` with your local settings (the defaults work for Docker Compose).

### 2. Start all services

```bash
make up-local
# or: docker compose --env-file .env.local up -d
```

This starts: PostgreSQL, Redis, Backend, Celery Worker, Celery Beat, Frontend, Nginx.

### 3. Run database migrations

```bash
make migrate
# or: docker compose exec backend alembic upgrade head
```

### 4. (Optional) Seed test data

```bash
make seed
# or: docker compose exec backend python -m app.scripts.seed_data
```

### 5. Access the application

| Service | URL |
|---|---|
| Web App | http://localhost |
| API (direct) | http://localhost:8000/api/v1 |
| API Docs | http://localhost:8000/api/docs |
| PgAdmin (dev) | http://localhost:5050 |
| Flower (Celery) | http://localhost:5555 |

---

## Dev Environment (AWS)

### 1. Configure AWS credentials

```bash
aws configure --profile saas-dev
```

### 2. Set dev environment variables

Create `.env.dev` (copy from `.env.example`) with:
- `ENVIRONMENT=dev`
- `DEBUG=false`
- `DATABASE_URL` → points to dev RDS instance
- `REDIS_URL` → points to dev ElastiCache
- SAP credentials for the dev SAP sandbox

### 3. Deploy

```bash
make deploy-dev
# or: ./aws/deploy.sh dev
```

---

## Production Deployment (AWS)

### First-time infrastructure setup

```bash
# Create the CloudFormation stack
aws cloudformation create-stack \
  --stack-name saas-erp-prod \
  --template-body file://aws/cloudformation.yml \
  --parameters \
    ParameterKey=Environment,ParameterValue=prod \
    ParameterKey=DBPassword,ParameterValue=<secure-password> \
    ParameterKey=JWTSecret,ParameterValue=<64-char-random-string> \
  --capabilities CAPABILITY_IAM \
  --region us-east-1

# Wait for stack creation (10-15 minutes)
aws cloudformation wait stack-create-complete --stack-name saas-erp-prod
```

### Deploy application

```bash
make deploy-prod
# This will ask for confirmation before deploying to production
```

The deploy script:
1. Builds Docker images
2. Tags with git SHA
3. Pushes to ECR
4. Updates ECS task definition
5. Updates ECS services (rolling deployment)
6. Waits for deployment to stabilize
7. Rolls back automatically on failure

---

## Environment Variables Reference

| Variable | Required | Description |
|---|---|---|
| `ENVIRONMENT` | Yes | `local`, `dev`, or `prod` |
| `DEBUG` | Yes | `true` in local/dev, `false` in prod |
| `SECRET_KEY` | Yes | App secret (min 32 chars) |
| `DATABASE_URL` | Yes | PostgreSQL async URL: `postgresql+asyncpg://user:pass@host:5432/db` |
| `REDIS_URL` | Yes | Redis URL: `redis://host:6379/0` |
| `CELERY_BROKER_URL` | Yes | Usually Redis database 1 |
| `CELERY_RESULT_BACKEND` | Yes | Usually Redis database 2 |
| `JWT_SECRET_KEY` | Yes | JWT signing secret (min 64 chars in prod) |
| `JWT_ALGORITHM` | No | Default: `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | Default: `30` |
| `SAP_HOST` | No | SAP hostname (leave empty to disable SAP) |
| `SAP_CLIENT` | No | SAP client number, e.g., `100` |
| `SAP_USER` | No | SAP API user |
| `SAP_PASSWORD` | No | SAP API password |
| `SAP_USE_REST_API` | No | `true` = OData REST, `false` = RFC |
| `SAP_BASE_URL` | No | OData base URL for cloud S/4HANA |
| `AWS_REGION` | No | AWS region, e.g., `us-east-1` |
| `AWS_ACCESS_KEY_ID` | No | AWS access key (use IAM role in ECS instead) |
| `AWS_SECRET_ACCESS_KEY` | No | AWS secret key (use IAM role in ECS instead) |
| `AWS_S3_BUCKET` | No | S3 bucket for file storage |
| `CORS_ORIGINS` | Yes | JSON array of allowed origins |

---

## SSL Setup (Production)

1. Obtain a certificate (AWS Certificate Manager is recommended):
   ```bash
   aws acm request-certificate \
     --domain-name yourdomain.com \
     --validation-method DNS
   ```

2. Update the CloudFormation stack with your certificate ARN.

3. The ALB handles SSL termination — nginx behind it runs HTTP.

---

## Database Operations

### Create migration

```bash
docker compose exec backend alembic revision --autogenerate -m "description"
```

### Run migrations

```bash
docker compose exec backend alembic upgrade head
```

### Rollback one migration

```bash
docker compose exec backend alembic downgrade -1
```

### Backup (production)

```bash
aws rds create-db-snapshot \
  --db-instance-identifier saas-erp-prod \
  --db-snapshot-identifier saas-erp-backup-$(date +%Y%m%d)
```

---

## Troubleshooting

### Backend won't start
```bash
docker compose logs backend
# Common cause: DATABASE_URL misconfigured, or postgres not ready
```

### Celery not processing tasks
```bash
docker compose logs celery-worker
# Check CELERY_BROKER_URL matches Redis service name
```

### SAP sync failing
```bash
# Check SAP connection
curl -X POST http://localhost/api/v1/sap/test-connection \
  -H "Authorization: Bearer <token>"

# View sync logs
curl http://localhost/api/v1/sap/sync/logs \
  -H "Authorization: Bearer <token>"
```

### Port conflicts
If port 80 is in use, edit `docker-compose.yml` to change `"80:80"` to `"8080:80"`.
