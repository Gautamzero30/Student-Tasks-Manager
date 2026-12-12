from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any


PRIORITIES = ("low", "medium", "high")


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    completed: bool
    created_at: str
    priority: str = "medium"
    due_date: str | None = None

    def to_dict(self) -> dict[str, int | str | bool | None]:
        return {
            "id": self.id,
            "title": self.title,
            "completed": self.completed,
            "created_at": self.created_at,
            "priority": self.priority,
            "due_date": self.due_date,
        }

    @classmethod
    def from_dict(cls, data: Any) -> Task:
        if not isinstance(data, dict):
            raise ValueError("task must be a JSON object")

        task_id = data.get("id")
        title = data.get("title")
        completed = data.get("completed")
        created_at = data.get("created_at")
        priority = data.get("priority", "medium")
        due_date = data.get("due_date")
        if type(task_id) is not int or task_id < 1:
            raise ValueError("task id must be a positive integer")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("task title must be a non-empty string")
        if not isinstance(completed, bool):
            raise ValueError("task completed value must be a boolean")
        if not isinstance(created_at, str):
            raise ValueError("task created_at value must be a string")
        try:
            datetime.fromisoformat(created_at)
        except ValueError as exc:
            raise ValueError("task created_at value must be an ISO 8601 timestamp") from exc
        if priority not in PRIORITIES:
            raise ValueError("task priority must be low, medium, or high")
        if due_date is not None:
            if not isinstance(due_date, str):
                raise ValueError("task due_date value must be a date or null")
            try:
                parsed_due_date = date.fromisoformat(due_date)
            except ValueError as exc:
                raise ValueError("task due_date value must be an ISO 8601 date") from exc
            if parsed_due_date.isoformat() != due_date:
                raise ValueError("task due_date value must use YYYY-MM-DD format")

        return cls(task_id, title, completed, created_at, priority, due_date)
