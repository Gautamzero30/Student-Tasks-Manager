from __future__ import annotations

import json
import os
import tempfile
from dataclasses import replace
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

from student_task_manager.models import PRIORITIES, Task


class TaskStoreError(Exception):
    """Raised when tasks cannot be read from or written to storage."""


class TaskNotFoundError(TaskStoreError):
    """Raised when a requested task ID does not exist."""


class TaskStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def list_tasks(self) -> list[Task]:
        return self._read()

    def add_task(
        self,
        title: str,
        priority: str = "medium",
        due_date: str | None = None,
    ) -> Task:
        normalized_title = title.strip()
        if not normalized_title:
            raise ValueError("task title cannot be empty")
        if priority not in PRIORITIES:
            raise ValueError("task priority must be low, medium, or high")
        if due_date is not None:
            try:
                parsed_due_date = date.fromisoformat(due_date)
            except ValueError as exc:
                raise ValueError("task due date must use YYYY-MM-DD format") from exc
            if parsed_due_date.isoformat() != due_date:
                raise ValueError("task due date must use YYYY-MM-DD format")

        tasks = self._read()
        task = Task(
            id=max((existing.id for existing in tasks), default=0) + 1,
            title=normalized_title,
            completed=False,
            created_at=datetime.now().astimezone().isoformat(timespec="seconds"),
            priority=priority,
            due_date=due_date,
        )
        self._write([*tasks, task])
        return task

    def complete_task(self, task_id: int) -> Task:
        tasks = self._read()
        for index, task in enumerate(tasks):
            if task.id == task_id:
                if task.completed:
                    return task
                updated_task = replace(task, completed=True)
                tasks[index] = updated_task
                self._write(tasks)
                return updated_task
        raise TaskNotFoundError(f"task with ID {task_id} was not found")

    def delete_task(self, task_id: int) -> Task:
        tasks = self._read()
        for index, task in enumerate(tasks):
            if task.id == task_id:
                deleted_task = tasks.pop(index)
                self._write(tasks)
                return deleted_task
        raise TaskNotFoundError(f"task with ID {task_id} was not found")

    def _read(self) -> list[Task]:
        try:
            with self.path.open(encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            return []
        except json.JSONDecodeError as exc:
            raise TaskStoreError(f"task file contains invalid JSON: {self.path}") from exc
        except UnicodeDecodeError as exc:
            raise TaskStoreError(f"task file is not valid UTF-8: {self.path}") from exc
        except OSError as exc:
            raise TaskStoreError(f"cannot read task file {self.path}: {exc}") from exc

        if not isinstance(data, list):
            raise TaskStoreError("task file must contain a JSON array")

        tasks: list[Task] = []
        seen_ids: set[int] = set()
        for index, entry in enumerate(data):
            try:
                task = Task.from_dict(entry)
            except ValueError as exc:
                raise TaskStoreError(f"invalid task at position {index + 1}: {exc}") from exc
            if task.id in seen_ids:
                raise TaskStoreError(f"duplicate task ID {task.id} in task file")
            seen_ids.add(task.id)
            tasks.append(task)
        return tasks

    def _write(self, tasks: Iterable[Task]) -> None:
        temporary_path: str | None = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = file.name
                json.dump([task.to_dict() for task in tasks], file, indent=2, ensure_ascii=False)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary_path, self.path)
        except (OSError, TypeError, ValueError) as exc:
            if temporary_path is not None:
                try:
                    os.unlink(temporary_path)
                except FileNotFoundError:
                    pass
                except OSError:
                    pass
            raise TaskStoreError(f"cannot write task file {self.path}: {exc}") from exc
