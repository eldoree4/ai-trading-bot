from celery import Celery
from app.config import settings

celery_app = Celery(
    "worker",
    broker=str(settings.REDIS_URL),
    backend=str(settings.REDIS_URL),
    include=["workers.tasks.ml_training", "workers.tasks.backtest_tasks", "workers.tasks.scheduled_jobs"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    beat_schedule={
        "retrain-models-weekly": {
            "task": "workers.tasks.scheduled_jobs.check_and_retrain_models",
            "schedule": 7 * 24 * 60 * 60,  # weekly
        },
        "forward-test-update": {
            "task": "workers.tasks.scheduled_jobs.update_all_forward_tests",
            "schedule": 60,  # every minute
        },
        "check-daily-reset": {
            "task": "workers.tasks.scheduled_jobs.reset_daily_metrics",
            "schedule": 24 * 60 * 60,  # daily
        },
    },
)
