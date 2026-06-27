from datetime import datetime
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING     = "pending"
    IN_PROGRESS = "in-progress"
    COMPLETED   = "completed"


class TaskPriority(str, Enum):
    LOW    = "low"
    MEDIUM = "medium"
    HIGH   = "high"


# ── Request schemas ──────────────────────────────────────────────────────────

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, examples=["Buy groceries"])
    description: Optional[str] = Field(None, max_length=2000)
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM

    model_config = {"str_strip_whitespace": True}


class TaskUpdate(BaseModel):
    """Full update — all fields required."""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    status: TaskStatus
    priority: TaskPriority

    model_config = {"str_strip_whitespace": True}


class TaskPatch(BaseModel):
    """Partial update — all fields optional."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None

    model_config = {"str_strip_whitespace": True}


# ── Response schema ───────────────────────────────────────────────────────────

class Task(BaseModel):
    id: str
    title: str
    description: Optional[str]
    status: TaskStatus
    priority: TaskPriority
    created_at: datetime
    updated_at: datetime


class TaskListResponse(BaseModel):
    total: int
    tasks: list[Task]
