"""Пакет history: реплика диалога и порт хранилища."""

from core.history.chat_turn import ChatTurn  # доменная реплика
from core.history.session_repository import SessionRepository, StoreUnavailableError  # порт и его ошибка

__all__ = ["ChatTurn", "SessionRepository", "StoreUnavailableError"]  # публичный интерфейс пакета
