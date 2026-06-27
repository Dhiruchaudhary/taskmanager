from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..database import TaskStore, get_store
from ..models import (
    Task,
    TaskCreate,
    TaskListResponse,
    TaskPatch,
    TaskPriority,
    TaskStatus,
    TaskUpdate,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


# ── LIST ─────────────────────────────────────────────────────────────────────

@router.get("", response_model=TaskListResponse, summary="List all tasks")
def list_tasks(
    status: Optional[TaskStatus]   = Query(None, description="Filter by status"),
    priority: Optional[TaskPriority] = Query(None, description="Filter by priority"),
    store: TaskStore = Depends(get_store),
):
    tasks = store.list_tasks(status=status, priority=priority)
    return TaskListResponse(total=len(tasks), tasks=tasks)


# ── GET ONE ───────────────────────────────────────────────────────────────────

@router.get("/{task_id}", response_model=Task, summary="Get a task by ID")
def get_task(task_id: str, store: TaskStore = Depends(get_store)):
    task = store.get_task(task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


# ── CREATE ────────────────────────────────────────────────────────────────────

@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED,
             summary="Create a new task")
def create_task(payload: TaskCreate, store: TaskStore = Depends(get_store)):
    return store.create_task(payload)


# ── FULL UPDATE (PUT) ─────────────────────────────────────────────────────────

@router.put("/{task_id}", response_model=Task, summary="Replace a task (full update)")
def update_task(task_id: str, payload: TaskUpdate, store: TaskStore = Depends(get_store)):
    task = store.update_task(task_id, payload)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


# ── PARTIAL UPDATE (PATCH) ────────────────────────────────────────────────────

@router.patch("/{task_id}", response_model=Task, summary="Partially update a task")
def patch_task(task_id: str, payload: TaskPatch, store: TaskStore = Depends(get_store)):
    task = store.patch_task(task_id, payload)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


# ── DELETE ────────────────────────────────────────────────────────────────────

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Delete a task")
def delete_task(task_id: str, store: TaskStore = Depends(get_store)):
    if not store.delete_task(task_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
