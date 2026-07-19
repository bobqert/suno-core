from pathlib import Path

from task_platform.infrastructure.database.connection import Database
from task_platform.infrastructure.database.events_repository import EventsRepository


def test_initialization_applies_schema_and_event_repository_persists_records(tmp_path: Path) -> None:
    database = Database(tmp_path / "platform.db")
    database.initialize()

    EventsRepository(database).append(
        level="INFO",
        category="test",
        message="Schema initialized",
        context={"test_case": "database"},
    )
    event = database.fetch_one("SELECT level, category, message, context_json FROM events")

    assert event is not None
    assert event["level"] == "INFO"
    assert event["category"] == "test"
    assert event["message"] == "Schema initialized"
    assert event["context_json"] == '{"test_case":"database"}'
    database.close()


def test_prune_older_than_removes_only_expired_events(tmp_path: Path) -> None:
    database = Database(tmp_path / "platform.db")
    database.initialize()
    repository = EventsRepository(database)
    repository.append(level="INFO", category="test", message="fresh", context={})

    database.execute(
        "INSERT INTO events(timestamp, level, category, message, context_json) "
        "VALUES (datetime('now', '-100 days'), 'INFO', 'test', 'stale', '{}')"
    )

    removed = repository.prune_older_than(30)

    assert removed == 1
    remaining = database.fetch_all("SELECT message FROM events")
    assert [row["message"] for row in remaining] == ["fresh"]
    database.close()
