from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

app = Celery("saas_erp")

app.conf.broker_url = settings.CELERY_BROKER_URL
app.conf.result_backend = settings.CELERY_RESULT_BACKEND
app.conf.task_serializer = "json"
app.conf.result_serializer = "json"
app.conf.accept_content = ["json"]
app.conf.timezone = "UTC"
app.conf.enable_utc = True

# Route tasks to specific queues for independent scaling
app.conf.task_routes = {
    "app.workers.tasks.sync_*": {"queue": "sync"},
    "app.workers.tasks.expire_*": {"queue": "promotions"},
    "app.workers.tasks.notify_*": {"queue": "notifications"},
    "app.workers.tasks.report_*": {"queue": "reports"},
}

# Queue definitions (used when starting workers with -Q flag)
app.conf.task_queues = {
    "default": {"exchange": "default", "routing_key": "default"},
    "sync": {"exchange": "sync", "routing_key": "sync"},
    "promotions": {"exchange": "promotions", "routing_key": "promotions"},
    "notifications": {"exchange": "notifications", "routing_key": "notifications"},
    "reports": {"exchange": "reports", "routing_key": "reports"},
}
app.conf.task_default_queue = "default"

# Retry policy for transient failures
app.conf.task_acks_late = True
app.conf.task_reject_on_worker_lost = True
app.conf.task_max_retries = 3

# Scheduled tasks (Celery Beat)
app.conf.beat_schedule = {
    # SAP delta sync every 15 minutes
    "sap-delta-sync": {
        "task": "app.workers.tasks.sync_sap_delta",
        "schedule": crontab(minute="*/15"),
        "kwargs": {"full_sync": False},
    },
    # Expire promotions once a day at midnight UTC
    "expire-promotions": {
        "task": "app.workers.tasks.expire_promotions",
        "schedule": crontab(hour=0, minute=0),
    },
    # Stock sync every 5 minutes (high-frequency)
    "sync-stock": {
        "task": "app.workers.tasks.sync_sap_stock",
        "schedule": crontab(minute="*/5"),
    },
    # Full SAP sync once per night at 2 AM UTC
    "sap-full-sync-nightly": {
        "task": "app.workers.tasks.sync_sap_delta",
        "schedule": crontab(hour=2, minute=0),
        "kwargs": {"full_sync": True},
    },
    # Weekly promotion analytics report (Monday 6 AM UTC)
    "weekly-promotion-report": {
        "task": "app.workers.tasks.report_promotion_summary",
        "schedule": crontab(hour=6, minute=0, day_of_week=1),
    },
}

app.autodiscover_tasks(["app.workers"])
