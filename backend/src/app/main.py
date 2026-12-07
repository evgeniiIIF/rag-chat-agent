"""Точка входа: uv run uvicorn app.main:app --reload."""

from app.create_app import create_app  # сборка приложения FastAPI

app = create_app()  # приложение для uvicorn
