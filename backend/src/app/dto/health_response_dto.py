"""Ответы healthcheck. Читать класс HealthResponseDto."""

from typing import Literal  # допускаются ровно два состояния

from pydantic import BaseModel  # модель данных


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class HealthResponseDto(BaseModel):
    """Состояние сервиса для healthcheck compose и Docker."""

    status: Literal["ok", "ready"]  # ok — живой; ready — база истории отвечает
