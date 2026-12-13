import csv
import json
from datetime import date, timedelta

import pytest

from student_task_manager.cli import main


def test_cli_add_view_complete_delete(tmp_path, capsys):
    data_file = tmp_path / "tasks.json"
    option = ["--data-file", str(data_file)]

    assert main([*option, "add", "Finish project"]) == 0
    assert "Added task #1: Finish project" in capsys.readouterr().out

    assert main([*option, "view"]) == 0
    assert "[ ] #1 Finish project" in capsys.readouterr().out

    assert main([*option, "complete", "1"]) == 0
    assert "Completed task #1" in capsys.readouterr().out
    assert json.loads(data_file.read_text(encoding="utf-8"))[0]["completed"] is True

    assert main([*option, "delete", "1"]) == 0
    assert "Deleted task #1" in capsys.readouterr().out
    assert json.loads(data_file.read_text(encoding="utf-8")) == []


def test_cli_reports_missing_task_and_empty_list(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]

    assert main([*option, "view"]) == 0
    assert capsys.readouterr().out.strip() == "No tasks found."

    assert main([*option, "delete", "5"]) == 1
    assert "task with ID 5 was not found" in capsys.readouterr().err


def test_cli_adds_and_displays_priority_and_due_date(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]

    assert main(
        [*option, "add", "Prepare presentation", "--priority", "high", "--due-date", "2026-12-20"]
    ) == 0
    assert "high priority, due 2026-12-20" in capsys.readouterr().out

    assert main([*option, "view"]) == 0
    output = capsys.readouterr().out
    assert "Prepare presentation | high | due 2026-12-20" in output


def test_cli_rejects_malformed_due_date(tmp_path):
    with pytest.raises(SystemExit) as exc_info:
        main(
            [
                "--data-file",
                str(tmp_path / "tasks.json"),
                "add",
                "Prepare presentation",
                "--due-date",
                "2026-2-3",
            ]
        )

    assert exc_info.value.code == 2


def test_cli_filters_tasks_by_status_and_priority(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]
    main([*option, "add", "Finish report", "--priority", "high"])
    main([*option, "add", "Read notes", "--priority", "low"])
    main([*option, "complete", "1"])
    capsys.readouterr()

    assert main([*option, "view", "--status", "open", "--priority", "low"]) == 0
    output = capsys.readouterr().out
    assert "Read notes" in output
    assert "Finish report" not in output

    assert main([*option, "view", "--status", "completed"]) == 0
    output = capsys.readouterr().out
    assert "Finish report" in output
    assert "Read notes" not in output


def test_cli_search_is_case_insensitive(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]
    main([*option, "add", "Review Biology Notes"])
    main([*option, "add", "Practice algebra"])
    capsys.readouterr()

    assert main([*option, "search", "biology"]) == 0
    output = capsys.readouterr().out
    assert "Review Biology Notes" in output
    assert "Practice algebra" not in output

    assert main([*option, "search", "chemistry"]) == 0
    assert capsys.readouterr().out.strip() == "No tasks found."


def test_cli_stats_counts_open_completed_and_deadlines(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    today = date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    main([*option, "add", "Overdue work", "--due-date", yesterday])
    main([*option, "add", "Due today", "--due-date", today])
    main([*option, "add", "Future work", "--due-date", tomorrow])
    main([*option, "add", "Finished late", "--due-date", yesterday])
    main([*option, "complete", "4"])
    capsys.readouterr()

    assert main([*option, "stats"]) == 0
    output = capsys.readouterr().out
    assert "Tasks: 4" in output
    assert "Open: 3" in output
    assert "Completed: 1" in output
    assert "Overdue: 1" in output
    assert "Due today: 1" in output
    assert "Completion rate: 25%" in output


def test_cli_stats_handles_empty_task_list(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]

    assert main([*option, "stats"]) == 0

    assert "Completion rate: 0%" in capsys.readouterr().out


def test_cli_exports_tasks_to_csv(tmp_path, capsys):
    data_file = tmp_path / "tasks.json"
    csv_file = tmp_path / "exports" / "tasks.csv"
    option = ["--data-file", str(data_file)]
    main([*option, "add", 'Read "The Hobbit", chapters 1-3', "--priority", "high"])
    main([*option, "complete", "1"])
    capsys.readouterr()

    assert main([*option, "export", str(csv_file)]) == 0
    assert f"Exported 1 tasks to {csv_file}" in capsys.readouterr().out

    with csv_file.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert rows[0]["title"] == 'Read "The Hobbit", chapters 1-3'
    assert rows[0]["completed"] == "True"
    assert rows[0]["priority"] == "high"
    assert rows[0]["due_date"] == ""


def test_cli_reports_csv_export_errors(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]
    parent_file = tmp_path / "not-a-directory"
    parent_file.write_text("file", encoding="utf-8")
    destination = parent_file / "tasks.csv"

    assert main([*option, "export", str(destination)]) == 1
    assert f"cannot export tasks to {destination}" in capsys.readouterr().err


def test_cli_edits_task_fields_and_clears_deadline(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]
    main([*option, "add", "Study history", "--due-date", "2026-12-20"])
    capsys.readouterr()

    assert main(
        [
            *option,
            "edit",
            "1",
            "--title",
            "Review history notes",
            "--priority",
            "high",
            "--due-date",
            "2026-12-25",
        ]
    ) == 0
    assert "Updated task #1: Review history notes" in capsys.readouterr().out

    assert main([*option, "edit", "1", "--clear-due-date"]) == 0
    capsys.readouterr()
    assert main([*option, "view"]) == 0
    output = capsys.readouterr().out
    assert "Review history notes | high" in output
    assert "due 2026-12-25" not in output


def test_cli_reopens_completed_task_and_requires_edit_options(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]
    main([*option, "add", "Finish lab"])
    main([*option, "complete", "1"])
    capsys.readouterr()

    assert main([*option, "reopen", "1"]) == 0
    assert "Reopened task #1: Finish lab" in capsys.readouterr().out
    assert main([*option, "view", "--status", "open"]) == 0
    assert "Finish lab" in capsys.readouterr().out

    assert main([*option, "edit", "1"]) == 1
    assert "provide at least one task field" in capsys.readouterr().err


def test_cli_search_rejects_empty_query(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]
    assert main([*option, "search", "   "]) == 1
    assert "search query cannot be empty" in capsys.readouterr().err


def test_cli_clear_completed_preserves_open_tasks(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]
    main([*option, "add", "Finish project"])
    main([*option, "add", "Read chapter 4"])
    main([*option, "complete", "1"])
    capsys.readouterr()

    assert main([*option, "clear-completed"]) == 0
    assert capsys.readouterr().out.strip() == "Removed 1 completed task."
    assert main([*option, "view"]) == 0
    assert capsys.readouterr().out.strip() == "[ ] #2 Read chapter 4"

    assert main([*option, "clear-completed"]) == 0
    assert capsys.readouterr().out.strip() == "Removed 0 completed tasks."


def test_cli_moves_task_to_requested_position(tmp_path, capsys):
    option = ["--data-file", str(tmp_path / "tasks.json")]
    main([*option, "add", "First task"])
    main([*option, "add", "Second task"])
    main([*option, "add", "Third task"])
    capsys.readouterr()

    assert main([*option, "move", "3", "1"]) == 0
    assert capsys.readouterr().out.strip() == "Moved task #3 to position 1: Third task"

    assert main([*option, "view"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "[ ] #3 Third task",
        "[ ] #1 First task",
        "[ ] #2 Second task",
    ]

    assert main([*option, "move", "3", "4"]) == 1
    assert "position must be between 1 and 3" in capsys.readouterr().err
