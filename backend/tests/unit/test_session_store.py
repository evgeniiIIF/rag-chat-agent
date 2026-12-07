from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.repositories import SessionStore
from core.history import ChatTurn


class Clock:
    """Управляемое время: TTL проверяется без ожидания."""

    def __init__(self, value: datetime) -> None:
        self.value = value

    def __call__(self) -> datetime:
        return self.value

    def advance(self, delta: timedelta) -> None:
        self.value += delta


def make_store(
    path: Path,
    *,
    ttl_hours: int = 24,
    clock: Callable[[], datetime] | None = None,
) -> SessionStore:
    return SessionStore(path, ttl_hours=ttl_hours, clock=clock)


def test_append_and_history_keep_pair_order(tmp_path: Path) -> None:
    store = make_store(tmp_path / "history.sqlite3")

    store.append("s1", "Первый вопрос", "Первый ответ", ["поиск", "ответ"])
    store.append("s1", "Второй вопрос", "Второй ответ", [])

    assert store.history("s1") == [
        ChatTurn(role="user", content="Первый вопрос", steps=[]),
        ChatTurn(role="assistant", content="Первый ответ", steps=["поиск", "ответ"]),
        ChatTurn(role="user", content="Второй вопрос", steps=[]),
        ChatTurn(role="assistant", content="Второй ответ", steps=[]),
    ]


def test_sessions_are_isolated(tmp_path: Path) -> None:
    store = make_store(tmp_path / "history.sqlite3")

    store.append("s1", "Q1", "A1", [])
    store.append("s2", "Q2", "A2", ["s2-step"])

    assert [turn.content for turn in store.history("s1")] == ["Q1", "A1"]
    assert [turn.content for turn in store.history("s2")] == ["Q2", "A2"]
    assert store.history("unknown") == []


def test_history_survives_new_store_instance(tmp_path: Path) -> None:
    path = tmp_path / "history.sqlite3"
    make_store(path).append("s1", "Q", "A", ["step"])

    assert [turn.content for turn in make_store(path).history("s1")] == ["Q", "A"]


def test_reset_is_idempotent(tmp_path: Path) -> None:
    store = make_store(tmp_path / "history.sqlite3")
    store.append("s1", "Q", "A", [])

    store.reset("s1")
    store.reset("s1")

    assert store.history("s1") == []


def test_purge_expired_removes_only_old_sessions(tmp_path: Path) -> None:
    clock = Clock(datetime(2026, 1, 1, 12, tzinfo=UTC))
    store = make_store(tmp_path / "history.sqlite3", ttl_hours=24, clock=clock)
    store.append("old", "Q-old", "A-old", [])
    clock.advance(timedelta(hours=24, seconds=1))
    store.append("new", "Q-new", "A-new", [])

    assert store.purge_expired() == 0
    assert [turn.content for turn in store.history("old")] == []
    assert [turn.content for turn in store.history("new")] == ["Q-new", "A-new"]


def test_purge_expired_reports_deleted_rows(tmp_path: Path) -> None:
    clock = Clock(datetime(2026, 1, 1, 12, tzinfo=UTC))
    store = make_store(tmp_path / "history.sqlite3", ttl_hours=24, clock=clock)
    store.append("old", "Q", "A", [])
    clock.advance(timedelta(hours=25))

    assert store.purge_expired() == 1
