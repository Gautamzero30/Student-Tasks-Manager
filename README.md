# Student Task Manager

A lightweight Python command-line app for adding, viewing, completing, and
deleting student tasks. Tasks are stored in a JSON file between runs.

## Requirements

- Python 3.10 or newer

The application uses only the Python standard library. Install pytest to run
the test suite:

```bash
python -m pip install -r requirements.txt
```

## Usage

Run commands from the repository root with `python -m student_task_manager`:

```bash
python -m student_task_manager add "Read chapter 4"
python -m student_task_manager view
python -m student_task_manager complete 1
python -m student_task_manager delete 1
```

`list` is also accepted as an alias for `view`. Task IDs are shown by the view
command and used by `complete` and `delete`.

By default, tasks are saved to `~/.student-task-manager/tasks.json`. To use a
different file, pass `--data-file PATH` before the command:

```bash
python -m student_task_manager --data-file ./tasks.json add "Study for biology"
```

The `STUDENT_TASKS_FILE` environment variable can set the same default path.
An explicit `--data-file` option takes precedence.

## Tests

```bash
python -m pytest
```
