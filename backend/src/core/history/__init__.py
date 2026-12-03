"""Пакет history: реплики диалога и SQLite-хранилище."""

from core.history.chat_turn import ChatTurn  # доменная реплика
from core.history.session_store import SessionStore, StoreUnavailableError  # хранилище и его ошибка

__all__ = ["ChatTurn", "SessionStore", "StoreUnavailableError"]  # публичный интерфейс пакета
