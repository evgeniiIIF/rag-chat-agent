"""Слой repositories: инфраструктура. SQLite-история сессий."""

from app.repositories.session_store import SessionStore  # реализация порта из core.history

__all__ = ["SessionStore"]  # публичный интерфейс пакета
