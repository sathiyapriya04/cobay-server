from typing import List, Optional

from fastapi import APIRouter, HTTPException, status

from app.schemas.task_schema import (
    TaskCreate,
    TaskOut,
    TaskUpdateStatus,
    TaskUpdate,
    WeeklySummaryOut,
)
from app.services import task_service, summary_service

router = APIRouter(prefix="/api", tags=["tasks"])


@router.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(task_in: TaskCreate):
    try:
        return await task_service.create_task(task_in)
    except Exception as e:
        error_msg = str(e)
        if "MongoDB" in error_msg or "connection" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database connection failed. Please ensure MongoDB is running."
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_msg
        )


@router.get("/tasks", response_model=List[TaskOut])
async def list_tasks(status: Optional[str] = None):
    try:
        return await task_service.list_tasks(status=status)
    except Exception as e:
        # Return empty list if database is not available
        print(f"Error listing tasks: {e}")
        return []


@router.get("/tasks/{task_id}", response_model=TaskOut)
async def get_task(task_id: str):
    task = await task_service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.patch("/tasks/{task_id}/status", response_model=TaskOut)
async def update_task_status(task_id: str, payload: TaskUpdateStatus):
    task = await task_service.update_task_status(task_id, payload.status)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.patch("/tasks/{task_id}", response_model=TaskOut)
async def update_task(task_id: str, payload: TaskUpdate):
    task = await task_service.update_task(task_id, payload)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: str):
    deleted = await task_service.delete_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    return None


# Weekly summaries for dashboard

@router.get("/summaries", response_model=List[WeeklySummaryOut])
async def list_summaries():
    return await summary_service.list_summaries()


@router.get("/summaries/{summary_id}", response_model=WeeklySummaryOut)
async def get_summary(summary_id: str):
    summary = await summary_service.get_summary(summary_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Summary not found")
    return summary
