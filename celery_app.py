import os
from celery import Celery
from celery.schedules import crontab

REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = os.environ.get("REDIS_PORT", "6379")
REDIS_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}/0"

# 1. Initialize Celery
celery_app = Celery(
    "worker",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["tasks"],
)


# 4. Configure Celery Beat Schedule
celery_app.conf.beat_schedule = {
    "run-cleanup-every-minute": {
        "task": "tasks.cleanup_old_data",
        "schedule": 60.0,  # Runs every 60 seconds
    },
    # Example using crontab (Every day at midnight)
    # "daily-midnight-task": {
    #     "task": "worker.cleanup_old_data",
    #     "schedule": crontab(minute=0, hour=0),
    # },
}
