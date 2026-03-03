import time
from celery_app import celery_app


# 2. Define a standard background task
@celery_app.task
def heavy_computation_task(name: str):
    time.sleep(5)  # Simulate long work
    return f"Hello {name}, task complete!"


# 3. Define a periodic task for Celery Beat
@celery_app.task
def cleanup_old_data():
    print("Running scheduled cleanup...")
    return "Cleanup Successful"
