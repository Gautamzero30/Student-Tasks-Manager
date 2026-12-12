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
