import os
from typing import List

from fastapi import FastAPI, Depends
import redis
import asyncio
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import User

app = FastAPI()

REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))


def get_redis():
    redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    return redis_client


@app.get("/data/{item_id}")
async def get_data(item_id: str, cache: redis.Redis = Depends(get_redis)):
    # 1. Check if the data is in the cache
    cached_value = cache.get(item_id)

    if cached_value:
        return {"data": cached_value, "source": "cache"}

    # 2. If not in cache, simulate a "heavy" operation (DB query, API call)
    await asyncio.sleep(2)  # Artificial delay
    fresh_data = f"Value for {item_id}"

    # 3. Store the result in Redis with an expiration (e.g., 60 seconds)
    cache.setex(item_id, 60, fresh_data)

    return {"data": fresh_data, "source": "database"}


@app.delete("/cache/{item_id}")
async def clear_cache(item_id: str, cache: redis.Redis = Depends(get_redis)):
    cache.delete(item_id)
    return {"message": f"Cache cleared for {item_id}"}


# =============================================================
from celery_app import celery_app
from tasks import heavy_computation_task
from celery.result import AsyncResult


class UserCreate(BaseModel):
    email: str
    is_active: bool = True


class UserRead(BaseModel):
    id: int
    email: str
    is_active: bool


@app.post("/trigger-task/{name}")
async def trigger_task(name: str):
    # .delay() sends the task to the Redis queue
    task = heavy_computation_task.delay(name)
    return {"task_id": task.id, "status": "Processing"}


@app.get("/status/{task_id}")
async def get_status(task_id: str):
    # Check the status of a specific task
    result = AsyncResult(task_id, app=celery_app)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None,
    }


@app.post("/users", response_model=UserRead)
def create_user(user_in: UserCreate, db: Session = Depends(get_db)):
    user = User(email=user_in.email, is_active=user_in.is_active)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.get("/users", response_model=List[UserRead])
def get_users(db: Session = Depends(get_db)):
    users = db.query(User).all()
    return users
