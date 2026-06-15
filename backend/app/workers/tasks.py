"""
Celery task definitions.

Pattern for async tasks:
    asyncio.run(async_main()) is called inside each task.
    This lets us reuse our async SQLAlchemy / httpx code without
    requiring an ASGI server context.

Queues:
    - sync          : SAP sync tasks
    - promotions    : promotion lifecycle tasks
    - notifications : outbound alerts / emails
    - reports       : analytics / reporting
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from celery import Task
from celery.utils.log import get_task_logger

from .celery_app import app

logger = get_task_logger(__name__)


# ---------------------------------------------------------------------------
# Base task class with common retry logic
# ---------------------------------------------------------------------------


class BaseTask(Task):
    """Base Celery Task with automatic retry on transient exceptions."""

    abstract = True
    max_retries = 3
    default_retry_delay = 60  # seconds

    def on_failure(self, exc: Exception, task_id: str, args: Any, kwargs: Any, einfo: Any) -> None:
        logger.error(
            f"Task {self.name}[{task_id}] FAILED: {exc}",
            exc_info=True,
        )

    def on_retry(self, exc: Exception, task_id: str, args: Any, kwargs: Any, einfo: Any) -> None:
        logger.warning(f"Task {self.name}[{task_id}] RETRY #{self.request.retries}: {exc}")

    def on_success(self, retval: Any, task_id: str, args: Any, kwargs: Any) -> None:
        logger.info(f"Task {self.name}[{task_id}] SUCCESS")


# ---------------------------------------------------------------------------
# DB session helper (sync wrapper around async session)
# ---------------------------------------------------------------------------


async def _get_db_session():
    """Create an async DB session for use inside Celery tasks."""
    from app.core.database import AsyncSessionLocal
    return AsyncSessionLocal()


# ---------------------------------------------------------------------------
# SAP sync tasks
# ---------------------------------------------------------------------------


@app.task(
    base=BaseTask,
    bind=True,
    name="app.workers.tasks.sync_sap_delta",
    queue="sync",
    soft_time_limit=600,   # 10 minutes
    time_limit=660,
)
def sync_sap_delta(
    self: BaseTask,
    tenant_ids: Optional[List[int]] = None,
    full_sync: bool = False,
) -> Dict:
    """
    Delta sync all SAP entity types for all active tenants (or a specific list).
    Runs every 15 minutes via Celery Beat.

    Args:
        tenant_ids: List of tenant IDs to sync. If None, syncs all active tenants.
        full_sync: If True, ignores the last sync token for a complete re-sync.
    """
    async def _run() -> Dict:
        from app.modules.sap.schemas import SyncTriggerRequest
        from app.modules.sap.service import SAPService
        from app.modules.sap.models import SyncEntityType

        session = await _get_db_session()
        results: Dict[str, Any] = {}

        try:
            # Resolve tenant list
            active_tenants = tenant_ids or await _get_active_tenant_ids(session)

            for tid in active_tenants:
                try:
                    svc = SAPService(session, tid)
                    sync_request = SyncTriggerRequest(
                        entity_types=[
                            SyncEntityType.BUSINESS_PARTNER,
                            SyncEntityType.MATERIAL,
                            SyncEntityType.SALES_ORDER,
                        ],
                        full_sync=full_sync,
                    )
                    resp = await svc.trigger_sync(sync_request)
                    results[str(tid)] = {
                        "created": resp.total_created,
                        "updated": resp.total_updated,
                        "failed": resp.total_failed,
                        "entity_results": [
                            {
                                "entity_type": r.entity_type,
                                "status": r.status,
                                "created": r.records_created,
                                "updated": r.records_updated,
                                "failed": r.records_failed,
                                "duration_s": r.duration_seconds,
                            }
                            for r in resp.results
                        ],
                    }
                    logger.info(
                        f"[sync_sap_delta] tenant={tid} "
                        f"created={resp.total_created} updated={resp.total_updated} "
                        f"failed={resp.total_failed}"
                    )
                except Exception as exc:
                    logger.error(f"[sync_sap_delta] tenant={tid} error: {exc}", exc_info=True)
                    results[str(tid)] = {"error": str(exc)}

        finally:
            await session.close()

        return {"synced_at": datetime.now(timezone.utc).isoformat(), "results": results}

    try:
        return asyncio.run(_run())
    except Exception as exc:
        logger.error(f"sync_sap_delta failed: {exc}", exc_info=True)
        raise self.retry(exc=exc, countdown=60)


@app.task(
    base=BaseTask,
    bind=True,
    name="app.workers.tasks.sync_sap_stock",
    queue="sync",
    soft_time_limit=180,
    time_limit=240,
)
def sync_sap_stock(
    self: BaseTask,
    tenant_ids: Optional[List[int]] = None,
    material: Optional[str] = None,
    plant: Optional[str] = None,
) -> Dict:
    """
    High-frequency stock level sync from SAP.
    Runs every 5 minutes via Celery Beat.
    """
    async def _run() -> Dict:
        from app.modules.sap.schemas import SyncTriggerRequest
        from app.modules.sap.service import SAPService
        from app.modules.sap.models import SyncEntityType

        session = await _get_db_session()
        results: Dict[str, Any] = {}

        try:
            active_tenants = tenant_ids or await _get_active_tenant_ids(session)
            for tid in active_tenants:
                try:
                    svc = SAPService(session, tid)
                    sync_request = SyncTriggerRequest(
                        entity_types=[SyncEntityType.STOCK],
                        full_sync=False,
                    )
                    resp = await svc.trigger_sync(sync_request)
                    results[str(tid)] = {
                        "created": resp.total_created,
                        "updated": resp.total_updated,
                    }
                except Exception as exc:
                    logger.error(f"[sync_sap_stock] tenant={tid}: {exc}")
                    results[str(tid)] = {"error": str(exc)}
        finally:
            await session.close()

        return {"synced_at": datetime.now(timezone.utc).isoformat(), "results": results}

    try:
        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)


@app.task(
    base=BaseTask,
    bind=True,
    name="app.workers.tasks.sync_sap_single_entity",
    queue="sync",
    soft_time_limit=120,
)
def sync_sap_single_entity(
    self: BaseTask,
    tenant_id: int,
    entity_type: str,
    sap_id: Optional[str] = None,
) -> Dict:
    """
    On-demand sync of a specific SAP entity type (or a single record by SAP ID).
    Called when a user manually triggers a refresh.
    """
    async def _run() -> Dict:
        from app.modules.sap.schemas import SyncTriggerRequest
        from app.modules.sap.service import SAPService
        from app.modules.sap.models import SyncEntityType

        session = await _get_db_session()
        try:
            svc = SAPService(session, tenant_id)
            sap_filter = f"BusinessPartner eq '{sap_id}'" if sap_id else None
            req = SyncTriggerRequest(
                entity_types=[SyncEntityType(entity_type)],
                full_sync=False,
                sap_filter=sap_filter,
            )
            resp = await svc.trigger_sync(req)
            return {
                "tenant_id": tenant_id,
                "entity_type": entity_type,
                "sap_id": sap_id,
                "created": resp.total_created,
                "updated": resp.total_updated,
                "failed": resp.total_failed,
            }
        finally:
            await session.close()

    try:
        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)


# ---------------------------------------------------------------------------
# Promotions tasks
# ---------------------------------------------------------------------------


@app.task(
    base=BaseTask,
    bind=True,
    name="app.workers.tasks.expire_promotions",
    queue="promotions",
    soft_time_limit=60,
)
def expire_promotions(self: BaseTask) -> Dict:
    """
    Mark promotions whose valid_to date has passed as EXPIRED.
    Runs daily at midnight UTC via Celery Beat.
    """
    async def _run() -> Dict:
        from app.modules.promotions.service import PromotionService
        from app.core.database import AsyncSessionLocal
        from sqlalchemy import select

        session = await _get_db_session()
        total_expired = 0

        try:
            # We need to iterate all tenants — use a simple approach
            # (replace with a proper Tenant model query in production)
            active_tenants = await _get_active_tenant_ids(session)
            for tid in active_tenants:
                svc = PromotionService(session)
                expired = await svc.expire_old_promotions()
                total_expired += expired
                if expired:
                    logger.info(f"[expire_promotions] tenant={tid}: expired {expired} promotions")
        finally:
            await session.close()

        return {
            "ran_at": datetime.now(timezone.utc).isoformat(),
            "total_expired": total_expired,
        }

    try:
        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=120)


@app.task(
    base=BaseTask,
    bind=True,
    name="app.workers.tasks.notify_promotion_expiring",
    queue="notifications",
    soft_time_limit=120,
)
def notify_promotion_expiring(self: BaseTask, days_ahead: int = 3) -> Dict:
    """
    Send notifications for promotions expiring within `days_ahead` days.
    Intended to be called daily.
    """
    async def _run() -> Dict:
        from app.core.database import AsyncSessionLocal
        from app.modules.promotions.models import Promotion, PromotionStatus
        from sqlalchemy import select, and_
        from datetime import timedelta

        session = await _get_db_session()
        notified = 0

        try:
            now = datetime.now(timezone.utc)
            cutoff = now + timedelta(days=days_ahead)
            q = select(Promotion).where(
                and_(
                    Promotion.status == PromotionStatus.ACTIVE,
                    Promotion.valid_to != None,  # noqa: E711
                    Promotion.valid_to <= cutoff,
                    Promotion.valid_to > now,
                )
            )
            result = await session.execute(q)
            expiring = result.scalars().all()

            for promo in expiring:
                # TODO: integrate with email / push notification service
                logger.info(
                    f"[notify_promotion_expiring] Promotion '{promo.name}' (id={promo.id}) "
                    f"expires at {promo.valid_to}"
                )
                notified += 1
        finally:
            await session.close()

        return {
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "days_ahead": days_ahead,
            "notifications_sent": notified,
        }

    try:
        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


# ---------------------------------------------------------------------------
# Reporting tasks
# ---------------------------------------------------------------------------


@app.task(
    base=BaseTask,
    bind=True,
    name="app.workers.tasks.report_promotion_summary",
    queue="reports",
    soft_time_limit=300,
)
def report_promotion_summary(self: BaseTask, tenant_ids: Optional[List[int]] = None) -> Dict:
    """
    Generate a weekly promotion usage summary.
    Runs every Monday at 6 AM UTC via Celery Beat.
    """
    async def _run() -> Dict:
        from app.modules.promotions.service import PromotionService
        from app.modules.promotions.models import PromotionStatus

        session = await _get_db_session()
        report: Dict[str, Any] = {}

        try:
            active_tenants = tenant_ids or await _get_active_tenant_ids(session)
            for tid in active_tenants:
                svc = PromotionService(session)
                paginated = await svc.list_promotions(tid, status=PromotionStatus.ACTIVE, page_size=200)
                tenant_summary = []
                for promo in paginated.items:
                    analytics = await svc.get_promotion_analytics(promo.id, tid)
                    if analytics:
                        tenant_summary.append({
                            "id": analytics.promotion_id,
                            "name": analytics.promotion_name,
                            "total_uses": analytics.total_uses,
                            "total_discount": float(analytics.total_discount_given),
                            "unique_customers": analytics.unique_customers,
                        })
                report[str(tid)] = tenant_summary
                logger.info(
                    f"[report_promotion_summary] tenant={tid}: "
                    f"{len(tenant_summary)} active promotions summarized"
                )
        finally:
            await session.close()

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "report": report,
        }

    try:
        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=180)


# ---------------------------------------------------------------------------
# Notification tasks
# ---------------------------------------------------------------------------


@app.task(
    base=BaseTask,
    bind=True,
    name="app.workers.tasks.notify_order_discount_applied",
    queue="notifications",
    soft_time_limit=30,
)
def notify_order_discount_applied(
    self: BaseTask,
    tenant_id: int,
    order_id: int,
    customer_id: Optional[int],
    promotion_names: List[str],
    total_discount: float,
) -> Dict:
    """
    Notify a customer (and optionally internal users) that promotions were applied to their order.
    Called immediately after apply_promotions_to_order.
    """
    async def _run() -> Dict:
        # TODO: integrate with email / SMS / push notification service
        logger.info(
            f"[notify_order_discount_applied] "
            f"tenant={tenant_id} order={order_id} customer={customer_id} "
            f"promotions={promotion_names} total_discount={total_discount}"
        )
        return {
            "notified_at": datetime.now(timezone.utc).isoformat(),
            "order_id": order_id,
            "customer_id": customer_id,
            "promotions": promotion_names,
            "discount": total_discount,
        }

    try:
        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=10)


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------


async def _get_active_tenant_ids(session) -> List[int]:
    """
    Return all active tenant IDs.
    Placeholder — replace with a proper Tenant model query.
    """
    try:
        from sqlalchemy import text
        result = await session.execute(
            text("SELECT id FROM tenants WHERE is_active = true LIMIT 1000")
        )
        return [row[0] for row in result.fetchall()]
    except Exception:
        # If tenants table doesn't exist yet, return empty list
        logger.warning("Could not query tenants table; no tenants to sync")
        return []
