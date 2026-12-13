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


def _validate_due_date(due_date: str | None) -> None:
    if due_date is None:
        return
    try:
        parsed_due_date = date.fromisoformat(due_date)
    except ValueError as exc:
        raise ValueError("task due date must use YYYY-MM-DD format") from exc
    if parsed_due_date.isoformat() != due_date:
        raise ValueError("task due date must use YYYY-MM-DD format")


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
        _validate_due_date(due_date)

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

    def update_task(
        self,
        task_id: int,
        *,
        title: str | None = None,
        priority: str | None = None,
        due_date: str | None = None,
        clear_due_date: bool = False,
    ) -> Task:
        if title is not None:
            title = title.strip()
            if not title:
                raise ValueError("task title cannot be empty")
        if priority is not None and priority not in PRIORITIES:
            raise ValueError("task priority must be low, medium, or high")
        if clear_due_date and due_date is not None:
            raise ValueError("choose a due date or clear it, not both")
        _validate_due_date(due_date)
        if title is None and priority is None and due_date is None and not clear_due_date:
            raise ValueError("provide at least one task field to update")

        tasks = self._read()
        for index, task in enumerate(tasks):
            if task.id == task_id:
                updated_task = replace(
                    task,
                    title=title if title is not None else task.title,
                    priority=priority if priority is not None else task.priority,
                    due_date=(
                        None
                        if clear_due_date
                        else due_date if due_date is not None else task.due_date
                    ),
                )
                if updated_task != task:
                    tasks[index] = updated_task
                    self._write(tasks)
                return updated_task
        raise TaskNotFoundError(f"task with ID {task_id} was not found")

    def complete_task(self, task_id: int) -> Task:
        return self._set_task_completed(task_id, True)

    def reopen_task(self, task_id: int) -> Task:
        return self._set_task_completed(task_id, False)

    def _set_task_completed(self, task_id: int, completed: bool) -> Task:
        tasks = self._read()
        for index, task in enumerate(tasks):
            if task.id == task_id:
                if task.completed == completed:
                    return task
                updated_task = replace(task, completed=completed)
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

    def clear_completed_tasks(self) -> int:
        tasks = self._read()
        remaining_tasks = [task for task in tasks if not task.completed]
        removed_count = len(tasks) - len(remaining_tasks)
        if removed_count:
            self._write(remaining_tasks)
        return removed_count

    def move_task(self, task_id: int, position: int) -> Task:
        tasks = self._read()
        for current_index, task in enumerate(tasks):
            if task.id == task_id:
                break
        else:
            raise TaskNotFoundError(f"task with ID {task_id} was not found")

        if not 1 <= position <= len(tasks):
            raise ValueError(f"position must be between 1 and {len(tasks)}")

        target_index = position - 1
        if current_index != target_index:
            tasks.insert(target_index, tasks.pop(current_index))
            self._write(tasks)
        return task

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
