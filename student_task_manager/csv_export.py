from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from student_task_manager.models import Task


class CsvExportError(Exception):
    """Raised when tasks cannot be exported to CSV."""


def export_tasks_csv(tasks: Iterable[Task], path: str | Path) -> int:
    destination = Path(path)
    fieldnames = ("id", "title", "completed", "priority", "due_date", "created_at")
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            task_count = 0
            for task in tasks:
                writer.writerow(task.to_dict())
                task_count += 1
    except OSError as exc:
        raise CsvExportError(f"cannot export tasks to {destination}: {exc}") from exc
    return task_count
