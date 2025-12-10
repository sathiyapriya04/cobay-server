from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    deadline: datetime


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    deadline: Optional[datetime] = None


class TaskUpdateStatus(BaseModel):
    status: str = Field(..., description="pending | completed")


class TaskOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    deadline: datetime
    status: str
    priority: str
    carry_count: int
    google_event_id: Optional[str] = None

    class Config:
        from_attributes = True


class WeeklySummaryOut(BaseModel):
    id: str
    week_start: datetime
    week_end: datetime
    completed_count: int
    incomplete_count: int
    completed_titles: List[str]
    incomplete_titles: List[str]
    created_at: datetime
