"""SQLite-хранилище пар «вопрос — ответ». Читать класс SessionStore."""

from __future__ import annotations  # отложенные аннотации типов

import sqlite3  # stdlib-хранилище без отдельного сервиса
from collections.abc import Callable, Iterator  # часы и итератор соединения
from contextlib import contextmanager  # соединение как контекст
from datetime import UTC, datetime, timedelta  # UTC и TTL
from pathlib import Path  # путь к файлу БД

from pydantic import TypeAdapter  # проверка JSON-массива шагов

from core.history.chat_turn import ChatTurn  # доменная реплика

STEP_ADAPTER = TypeAdapter(list[str])  # шаги читаем и пишем одним типом


class StoreUnavailableError(RuntimeError):
    """Файл истории недоступен: нет прав, диск, битая БД."""


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class SessionStore:
    """Хранит пары реплик по сессиям и лениво удаляет истёкшие."""

    def __init__(
        self,
        db_path: str | Path,
        ttl_hours: int = 24,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        """Запомнить путь, TTL и часы; создать схему."""
        self._path = Path(db_path)  # файл SQLite
        self._ttl = timedelta(hours=ttl_hours)  # сколько живёт сессия
        self._clock = clock or _utc_now  # часы можно подменить в тестах
        self._path.parent.mkdir(parents=True, exist_ok=True)  # папка .state
        self._init_schema()  # таблица и индексы

    def append(self, session_id: str, question: str, answer: str, steps: list[str]) -> None:
        """Сохранить пару целиком: вопрос, ответ и шаги."""
        user_turn = ChatTurn(role="user", content=question)  # проверить вопрос
        assistant_turn = ChatTurn(role="assistant", content=answer, steps=steps)  # проверить ответ
        with self._connect() as connection:  # одна транзакция на пару
            self._purge(connection, self._cutoff())  # ленивая очистка перед записью
            connection.execute(
                "INSERT INTO exchanges (session_id, question, answer, steps, created_at) VALUES (?, ?, ?, ?, ?)",
                (
                    session_id,
                    user_turn.content,
                    assistant_turn.content,
                    STEP_ADAPTER.dump_json(assistant_turn.steps).decode("utf-8"),
                    self._stamp(),
                ),
            )

    def history(self, session_id: str) -> list[ChatTurn]:
        """Вернуть реплики сессии по порядку записи."""
        with self._connect() as connection:  # читаем и чистим в одном соединении
            self._purge(connection, self._cutoff())  # истёкшие сессии не отдаём
            rows = connection.execute(
                "SELECT question, answer, steps FROM exchanges WHERE session_id = ? ORDER BY id ASC",
                (session_id,),
            ).fetchall()
        return self._turns(rows)

    def reset(self, session_id: str) -> None:
        """Удалить историю сессии; неизвестная сессия — не ошибка."""
        with self._connect() as connection:  # одна транзакция
            connection.execute("DELETE FROM exchanges WHERE session_id = ?", (session_id,))

    def purge_expired(self) -> int:
        """Удалить пары старше TTL и вернуть их число."""
        with self._connect() as connection:  # одна транзакция
            return self._purge(connection, self._cutoff())

    def ping(self) -> None:
        """Проверить, что файл истории отвечает; ошибка -> StoreUnavailableError."""
        try:  # readiness-проверка не должна падать трейсбеком в лог
            with self._connect() as connection:
                connection.execute("SELECT 1").fetchone()
        except sqlite3.Error as error:
            raise StoreUnavailableError(str(error)) from error

    # ДЕТАЛИ: ниже фасада.
    def _init_schema(self) -> None:
        """Создать таблицу и индексы, если их ещё нет."""
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS exchanges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    steps TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """,
            )
            connection.execute("CREATE INDEX IF NOT EXISTS idx_exchanges_session ON exchanges (session_id, id)")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_exchanges_created ON exchanges (created_at)")

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Соединение с WAL и таймаутом; закрыть после работы."""
        connection = sqlite3.connect(self._path, timeout=5)  # блокировки ждём до 5 секунд
        connection.row_factory = sqlite3.Row  # строки по имени колонки
        connection.execute("PRAGMA journal_mode=WAL")  # две вкладки не блокируют чтение
        connection.execute("PRAGMA busy_timeout=5000")  # ждать освобождения записи
        try:
            yield connection
            connection.commit()  # фиксируем только успешную работу
        finally:
            connection.close()  # соединение не копим

    def _purge(self, connection: sqlite3.Connection, cutoff: str) -> int:
        """Удалить записи старше cutoff."""
        cursor = connection.execute("DELETE FROM exchanges WHERE created_at < ?", (cutoff,))
        return cursor.rowcount

    def _turns(self, rows: list[sqlite3.Row]) -> list[ChatTurn]:
        """Развернуть пары в хронологический список реплик."""
        turns: list[ChatTurn] = []  # результат
        for row in rows:
            turns.append(ChatTurn(role="user", content=row["question"]))
            turns.append(
                ChatTurn(
                    role="assistant",
                    content=row["answer"],
                    steps=STEP_ADAPTER.validate_json(row["steps"]),
                ),
            )
        return turns

    def _cutoff(self) -> str:
        """Граница TTL в том же формате, что created_at."""
        return _stamp(self._now() - self._ttl)

    def _now(self) -> datetime:
        """Текущее время в UTC, даже если тестовые часы наивные."""
        value = self._clock()
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)

    def _stamp(self) -> str:
        """Время записи в UTC ISO-8601."""
        return _stamp(self._now())


def _utc_now() -> datetime:
    """Часы по умолчанию."""
    return datetime.now(UTC)


def _stamp(value: datetime) -> str:
    """Единый формат времени для лексикографического сравнения."""
    return value.astimezone(UTC).isoformat(timespec="milliseconds")
