"""Слой services: сценарии приложения. Не знает про HTTP и SQL."""

from app.services.chat_service import ChatService  # сценарий чата

__all__ = ["ChatService"]  # публичный интерфейс пакета
