"""Точка входа: uv run uvicorn app.main:app --reload."""

from app.app_factory import AppFactory  # сборка приложения FastAPI

app = AppFactory().create()  # приложение для uvicorn
