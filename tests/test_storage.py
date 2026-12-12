import json

import pytest

from student_task_manager.storage import TaskNotFoundError, TaskStore, TaskStoreError


def test_tasks_persist_and_ids_increase_after_delete(tmp_path):
    path = tmp_path / "nested" / "tasks.json"
    store = TaskStore(path)

    first = store.add_task("Read chapter 1")
    second = store.add_task("Submit assignment")
    store.complete_task(first.id)
    store.delete_task(second.id)

    reloaded = TaskStore(path)
    assert [(task.id, task.title, task.completed) for task in reloaded.list_tasks()] == [
        (1, "Read chapter 1", True)
    ]
    assert reloaded.add_task("Prepare for exam").id == 2


def test_task_priority_and_due_date_persist(tmp_path):
    store = TaskStore(tmp_path / "tasks.json")

    task = store.add_task("Submit project", priority="high", due_date="2026-12-20")

    assert task.priority == "high"
    assert task.due_date == "2026-12-20"
    reloaded = TaskStore(store.path).list_tasks()[0]
    assert reloaded.priority == "high"
    assert reloaded.due_date == "2026-12-20"


def test_legacy_task_defaults_to_medium_priority(tmp_path):
    path = tmp_path / "tasks.json"
    path.write_text(
        '[{"id": 1, "title": "Old task", "completed": false, '
        '"created_at": "2026-01-01T10:00:00"}]',
        encoding="utf-8",
    )

    task = TaskStore(path).list_tasks()[0]

    assert task.priority == "medium"
    assert task.due_date is None


@pytest.mark.parametrize(
    ("priority", "due_date", "message"),
    [
        ("urgent", None, "priority must be low, medium, or high"),
        ("high", "2026-2-3", "due date must use YYYY-MM-DD format"),
    ],
)
def test_invalid_task_metadata_is_rejected(tmp_path, priority, due_date, message):
    with pytest.raises(ValueError, match=message):
        TaskStore(tmp_path / "tasks.json").add_task(
            "Study", priority=priority, due_date=due_date
        )


def test_empty_title_is_rejected_without_writing(tmp_path):
    path = tmp_path / "tasks.json"
    store = TaskStore(path)

    with pytest.raises(ValueError, match="cannot be empty"):
        store.add_task("  ")

    assert not path.exists()


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        ("not json", "invalid JSON"),
        ('{"id": 1}', "JSON array"),
        ('[{"id": 1}]', "invalid task at position 1"),
        (
            '[{"id": 1, "title": "A", "completed": false, '
            '"created_at": "2026-01-01T10:00:00", "extra": 1}, '
            '{"id": 1, "title": "B", "completed": false, '
            '"created_at": "2026-01-01T10:00:00"}]',
            "duplicate task ID",
        ),
    ],
)
def test_invalid_storage_is_reported(tmp_path, contents, message):
    path = tmp_path / "tasks.json"
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(TaskStoreError, match=message):
        TaskStore(path).list_tasks()


def test_missing_task_raises_clear_error(tmp_path):
    store = TaskStore(tmp_path / "tasks.json")

    with pytest.raises(TaskNotFoundError, match="ID 12 was not found"):
        store.complete_task(12)


def test_invalid_utf8_storage_is_reported(tmp_path):
    path = tmp_path / "tasks.json"
    path.write_bytes(b"\xff")

    with pytest.raises(TaskStoreError, match="not valid UTF-8"):
        TaskStore(path).list_tasks()
