"""Слой api: роутеры FastAPI. Читать api_router."""

from fastapi import APIRouter  # сборка маршрутов

from app.api import chat, health, session  # роутеры по ресурсам

api_router = APIRouter()  # все маршруты приложения
api_router.include_router(chat.router)  # POST /chat
api_router.include_router(session.router)  # /session/history, /session/reset
api_router.include_router(health.router)  # /health, /health/readiness

__all__ = ["api_router"]  # публичный интерфейс пакета
