# Student Task Manager

A lightweight command-line task manager for keeping coursework organized.
It uses Python's standard library and stores tasks locally in JSON.

## Features

- Create tasks with a priority and optional deadline
- Find tasks by title, completion status, or priority
- Update task details or reopen completed work
- Track open, completed, overdue, and due-today work
- Mark tasks complete or remove them
- Export tasks to CSV for spreadsheets and backups
- Keep existing task files working when upgrading

## Requirements

- Python 3.10 or newer

The application has no runtime dependencies. Install the test dependency with:

```bash
python -m pip install -r requirements.txt
```

## Get started

Run commands from this directory. Add a task, then review your open high-priority
work:

```bash
python -m student_task_manager add "Prepare for exams" --priority high --due-date 2026-12-20
python -m student_task_manager view --status open --priority high
```

By default, tasks are saved to `~/.student-task-manager/tasks.json`. Set
`STUDENT_TASKS_FILE` or pass `--data-file PATH` before the command to choose a
different file:

```bash
python -m student_task_manager --data-file ./tasks.json add "Read chapter 4"
```

## Commands

| Command | What it does |
| --- | --- |
| `add TITLE [--priority low\|medium\|high] [--due-date YYYY-MM-DD]` | Create a task |
| `view [--status all\|open\|completed] [--priority PRIORITY]` | List and filter tasks |
| `search WORDS` | Find tasks by title, without case sensitivity |
| `complete ID` | Mark a task complete |
| `edit ID [--title TITLE] [--priority PRIORITY] [--due-date YYYY-MM-DD]` | Update task details |
| `edit ID --clear-due-date` | Remove a task deadline |
| `reopen ID` | Move a completed task back to open |
| `delete ID` | Remove a task |
| `stats` | Show completion, overdue, and due-today counts |
| `export PATH.csv` | Write all tasks to a CSV file |

`list` is also available as an alias for `view`. Task IDs are shown by `view`
and used by `complete` and `delete`.

## Tests

Run the test suite from this directory:

```bash
python -m pytest
```

GitHub Actions runs the tests on Python 3.10, 3.12, and 3.14 for pushes and pull
requests.
