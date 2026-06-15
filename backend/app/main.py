from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.core.config import settings
from app.core.exceptions import (
    NotFoundError, ForbiddenError, ConflictError, UnauthorizedError, ValidationError,
    handle_not_found, handle_forbidden, handle_conflict, handle_unauthorized,
    handle_validation_error, handle_request_validation, handle_general_exception,
    register_exception_handlers,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    if settings.ENVIRONMENT in ("local", "development"):
        from app.core.database import engine, Base
        # Import all models so Base.metadata knows about them
        import app.modules.auth.models  # noqa
        import app.modules.crm.models  # noqa
        import app.modules.erp.accounting.models  # noqa
        import app.modules.erp.hr.models  # noqa
        import app.modules.erp.purchase.models  # noqa
        import app.modules.inventory.models  # noqa
        import app.modules.sales.models  # noqa
        import app.modules.promotions.models  # noqa
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    from app.core.database import engine
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    description="SaaS ERP+CRM Platform API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
register_exception_handlers(app)


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok", "service": "saas-erp"}


# Include routers
from app.modules.auth.routes import router as auth_router
from app.modules.crm.routes import router as crm_router
from app.modules.erp.accounting.routes import router as accounting_router
from app.modules.erp.hr.routes import router as hr_router
from app.modules.erp.purchase.routes import router as purchase_router
from app.modules.inventory.routes import router as inventory_router
from app.modules.sales.routes import router as sales_router
from app.modules.promotions.routes import router as promotions_router

app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(crm_router, prefix=settings.API_V1_STR)
app.include_router(accounting_router, prefix=settings.API_V1_STR)
app.include_router(hr_router, prefix=settings.API_V1_STR)
app.include_router(purchase_router, prefix=settings.API_V1_STR)
app.include_router(inventory_router, prefix=settings.API_V1_STR)
app.include_router(sales_router, prefix=settings.API_V1_STR)
app.include_router(promotions_router, prefix=settings.API_V1_STR)


@app.get("/", tags=["root"])
async def root():
    return {
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/api/docs",
        "health": "/health",
    }
