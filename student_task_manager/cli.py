from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path
from typing import Sequence

from student_task_manager.csv_export import CsvExportError, export_tasks_csv
from student_task_manager.models import PRIORITIES
from student_task_manager.storage import TaskStore, TaskStoreError


def _iso_date(value: str) -> str:
    try:
        parsed_date = date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must use YYYY-MM-DD format") from exc
    if parsed_date.isoformat() != value:
        raise argparse.ArgumentTypeError("must use YYYY-MM-DD format")
    return value


def _positive_int(value: str) -> int:
    try:
        task_id = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if task_id < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return task_id


def _build_parser() -> argparse.ArgumentParser:
    default_data_file = Path(
        os.environ.get(
            "STUDENT_TASKS_FILE",
            str(Path.home() / ".student-task-manager" / "tasks.json"),
        )
    )
    parser = argparse.ArgumentParser(
        prog="student-task-manager",
        description="Manage your student tasks from the command line.",
    )
    parser.add_argument(
        "--data-file",
        type=Path,
        default=default_data_file,
        help=f"JSON storage file (default: {default_data_file})",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add_command = commands.add_parser("add", help="add a new task")
    add_command.add_argument("title", help="task title")
    add_command.add_argument(
        "--priority",
        choices=PRIORITIES,
        default="medium",
        help="task priority (default: medium)",
    )
    add_command.add_argument(
        "--due-date",
        type=_iso_date,
        help="task deadline in YYYY-MM-DD format",
    )

    view_command = commands.add_parser("view", aliases=["list"], help="view tasks")
    view_command.add_argument(
        "--status",
        choices=("all", "open", "completed"),
        default="all",
        help="filter by completion status",
    )
    view_command.add_argument(
        "--priority",
        choices=PRIORITIES,
        help="filter by priority",
    )

    search_command = commands.add_parser("search", help="find tasks by title")
    search_command.add_argument("query", help="word or phrase to find")

    commands.add_parser("stats", help="show task progress and deadlines")

    export_command = commands.add_parser("export", help="export tasks to a CSV file")
    export_command.add_argument("path", type=Path, help="destination CSV file")

    edit_command = commands.add_parser("edit", help="change a task's details")
    edit_command.add_argument("task_id", type=_positive_int, help="task ID")
    edit_command.add_argument("--title", help="new task title")
    edit_command.add_argument("--priority", choices=PRIORITIES, help="new priority")
    due_date_options = edit_command.add_mutually_exclusive_group()
    due_date_options.add_argument(
        "--due-date",
        type=_iso_date,
        help="new deadline in YYYY-MM-DD format",
    )
    due_date_options.add_argument(
        "--clear-due-date",
        action="store_true",
        help="remove the task deadline",
    )

    complete_command = commands.add_parser("complete", help="mark a task as complete")
    complete_command.add_argument("task_id", type=_positive_int, help="task ID")

    reopen_command = commands.add_parser("reopen", help="mark a completed task as open")
    reopen_command.add_argument("task_id", type=_positive_int, help="task ID")

    delete_command = commands.add_parser("delete", help="delete a task")
    delete_command.add_argument("task_id", type=_positive_int, help="task ID")
    commands.add_parser("clear-completed", help="remove all completed tasks")

    move_command = commands.add_parser("move", help="change a task's position")
    move_command.add_argument("task_id", type=_positive_int, help="task ID")
    move_command.add_argument("position", type=_positive_int, help="new 1-based position")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    store = TaskStore(args.data_file)

    try:
        if args.command == "add":
            task = store.add_task(args.title, args.priority, args.due_date)
            details = f" ({task.priority} priority"
            if task.due_date:
                details += f", due {task.due_date}"
            print(f"Added task #{task.id}: {task.title}{details})")
        elif args.command in {"view", "list", "search"}:
            tasks = store.list_tasks()
            if args.command == "search":
                query = args.query.strip()
                if not query:
                    raise ValueError("search query cannot be empty")
                query = query.casefold()
                tasks = [task for task in tasks if query in task.title.casefold()]
            else:
                if args.status == "open":
                    tasks = [task for task in tasks if not task.completed]
                elif args.status == "completed":
                    tasks = [task for task in tasks if task.completed]
                if args.priority:
                    tasks = [task for task in tasks if task.priority == args.priority]
            if not tasks:
                print("No tasks found.")
            else:
                for task in tasks:
                    status = "x" if task.completed else " "
                    details = f" | {task.priority}"
                    if task.due_date:
                        details += f" | due {task.due_date}"
                    print(f"[{status}] #{task.id} {task.title}{details}")
        elif args.command == "stats":
            tasks = store.list_tasks()
            today = date.today().isoformat()
            completed = sum(task.completed for task in tasks)
            open_tasks = len(tasks) - completed
            overdue = sum(
                not task.completed and task.due_date is not None and task.due_date < today
                for task in tasks
            )
            due_today = sum(
                not task.completed and task.due_date == today for task in tasks
            )
            completion_rate = round(completed / len(tasks) * 100) if tasks else 0
            print(f"Tasks: {len(tasks)}")
            print(f"Open: {open_tasks}")
            print(f"Completed: {completed}")
            print(f"Overdue: {overdue}")
            print(f"Due today: {due_today}")
            print(f"Completion rate: {completion_rate}%")
        elif args.command == "export":
            task_count = export_tasks_csv(store.list_tasks(), args.path)
            print(f"Exported {task_count} tasks to {args.path}")
        elif args.command == "edit":
            task = store.update_task(
                args.task_id,
                title=args.title,
                priority=args.priority,
                due_date=args.due_date,
                clear_due_date=args.clear_due_date,
            )
            print(f"Updated task #{task.id}: {task.title}")
        elif args.command == "complete":
            task = store.complete_task(args.task_id)
            print(f"Completed task #{task.id}: {task.title}")
        elif args.command == "reopen":
            task = store.reopen_task(args.task_id)
            print(f"Reopened task #{task.id}: {task.title}")
        elif args.command == "delete":
            task = store.delete_task(args.task_id)
            print(f"Deleted task #{task.id}: {task.title}")
        elif args.command == "clear-completed":
            removed_count = store.clear_completed_tasks()
            task_label = "task" if removed_count == 1 else "tasks"
            print(f"Removed {removed_count} completed {task_label}.")
        elif args.command == "move":
            task = store.move_task(args.task_id, args.position)
            print(f"Moved task #{task.id} to position {args.position}: {task.title}")
    except (CsvExportError, TaskStoreError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0
