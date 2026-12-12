import json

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
