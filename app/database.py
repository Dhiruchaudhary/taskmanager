"""
Thread-safe in-memory task store with optional JSON-file persistence.

Set DATA_FILE=/path/to/tasks.json in your .env to enable persistence.
Leave it blank (default) for pure in-memory mode.
"""

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .models import Task, TaskCreate, TaskPatch, TaskUpdate, TaskPriority, TaskStatus


class TaskStore:
    def __init__(self, data_file: Optional[str] = None) -> None:
        self._lock = threading.Lock()
        self._tasks: dict[str, Task] = {}
        self._data_file = Path(data_file) if data_file else None

        if self._data_file:
            self._load()

    # ── persistence ──────────────────────────────────────────────────────────

    def _load(self) -> None:
        if self._data_file and self._data_file.exists():
            try:
                raw = json.loads(self._data_file.read_text())
                self._tasks = {k: Task(**v) for k, v in raw.items()}
            except Exception as exc:
                print(f"[store] Failed to load {self._data_file}: {exc}")

    def _save(self) -> None:
        if not self._data_file:
            return
        try:
            self._data_file.parent.mkdir(parents=True, exist_ok=True)
            payload = {k: v.model_dump(mode="json") for k, v in self._tasks.items()}
            self._data_file.write_text(json.dumps(payload, indent=2, default=str))
        except Exception as exc:
            print(f"[store] Failed to save {self._data_file}: {exc}")

    # ── CRUD ─────────────────────────────────────────────────────────────────

    def list_tasks(
        self,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
    ) -> list[Task]:
        with self._lock:
            tasks = list(self._tasks.values())

        if status:
            tasks = [t for t in tasks if t.status == status]
        if priority:
            tasks = [t for t in tasks if t.priority == priority]

        return sorted(tasks, key=lambda t: t.created_at, reverse=True)

    def get_task(self, task_id: str) -> Optional[Task]:
        with self._lock:
            return self._tasks.get(task_id)

    def create_task(self, payload: TaskCreate) -> Task:
        now = datetime.now(timezone.utc)
        task = Task(
            id=str(uuid.uuid4()),
            created_at=now,
            updated_at=now,
            **payload.model_dump(),
        )
        with self._lock:
            self._tasks[task.id] = task
            self._save()
        return task

    def update_task(self, task_id: str, payload: TaskUpdate) -> Optional[Task]:
        with self._lock:
            if task_id not in self._tasks:
                return None
            existing = self._tasks[task_id]
            updated = existing.model_copy(
                update={**payload.model_dump(), "updated_at": datetime.now(timezone.utc)}
            )
            self._tasks[task_id] = updated
            self._save()
        return updated

    def patch_task(self, task_id: str, payload: TaskPatch) -> Optional[Task]:
        with self._lock:
            if task_id not in self._tasks:
                return None
            existing = self._tasks[task_id]
            changes = {k: v for k, v in payload.model_dump().items() if v is not None}
            changes["updated_at"] = datetime.now(timezone.utc)
            updated = existing.model_copy(update=changes)
            self._tasks[task_id] = updated
            self._save()
        return updated

    def delete_task(self, task_id: str) -> bool:
        with self._lock:
            if task_id not in self._tasks:
                return False
            del self._tasks[task_id]
            self._save()
        return True


# Singleton — imported by the router
_store: Optional[TaskStore] = None


def get_store() -> TaskStore:
    global _store
    if _store is None:
        raise RuntimeError("Store not initialised. Call init_store() first.")
    return _store


def init_store(data_file: Optional[str] = None) -> TaskStore:
    global _store
    _store = TaskStore(data_file)
    return _store
