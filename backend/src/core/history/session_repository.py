"""Порт хранилища истории и его ошибка. Читать Protocol SessionRepository и класс StoreUnavailableError."""

from __future__ import annotations  # отложенные аннотации типов

from typing import Protocol  # порт: сценарий не знает про SQLite

from core.history.chat_turn import ChatTurn  # доменная реплика


class StoreUnavailableError(RuntimeError):
    """Файл истории недоступен: нет прав, диск, битая БД."""


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class SessionRepository(Protocol):
    """Что сценарий чата ждёт от хранилища истории; реализация живёт в app/repositories."""

    def history(self, session_id: str) -> list[ChatTurn]:
        """Реплики сессии по порядку записи."""
        ...

    def append(self, session_id: str, question: str, answer: str, steps: list[str]) -> None:
        """Сохранить пару «вопрос — ответ» одной транзакцией."""
        ...

    def reset(self, session_id: str) -> None:
        """Удалить историю сессии."""
        ...
