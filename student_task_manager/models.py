from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    completed: bool
    created_at: str

    def to_dict(self) -> dict[str, int | str | bool]:
        return {
            "id": self.id,
            "title": self.title,
            "completed": self.completed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Any) -> Task:
        if not isinstance(data, dict):
            raise ValueError("task must be a JSON object")

        task_id = data.get("id")
        title = data.get("title")
        completed = data.get("completed")
        created_at = data.get("created_at")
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

        return cls(task_id, title, completed, created_at)
