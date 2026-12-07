"""Провайдеры зависимостей для маршрутов. Читать класс Dependencies и функции get_*."""

from __future__ import annotations  # отложенные аннотации типов

from dataclasses import dataclass  # неизменяемый контейнер собранных зависимостей
from typing import Annotated, cast  # тип параметра и единственный cast на границе Starlette

from fastapi import Depends, Request  # источник зависимостей и HTTP-запрос

from app.repositories import SessionStore  # SQLite-история
from app.services import ChatService  # сценарий чата
from core import Tracer  # трассировщик


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
@dataclass(frozen=True)  # собирается один раз на старте
class Dependencies:
    """Всё, что живёт от старта до остановки приложения; не сервис, а проводка."""

    tracer: Tracer  # трассировка запросов
    session_store: SessionStore  # история сессий
    chat_service: ChatService  # сценарий чата


def get_dependencies(request: Request) -> Dependencies:
    """Собранные при старте зависимости; `app.state` у Starlette нетипизирован, поэтому cast."""
    return cast(Dependencies, request.app.state.dependencies)


def get_tracer(dependencies: Annotated[Dependencies, Depends(get_dependencies)]) -> Tracer:
    """Трассировщик приложения."""
    return dependencies.tracer


def get_session_store(dependencies: Annotated[Dependencies, Depends(get_dependencies)]) -> SessionStore:
    """Хранилище истории сессий."""
    return dependencies.session_store


def get_chat_service(dependencies: Annotated[Dependencies, Depends(get_dependencies)]) -> ChatService:
    """Сценарий чата."""
    return dependencies.chat_service
