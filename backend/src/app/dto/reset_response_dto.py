"""Ответ POST /session/reset. Читать класс ResetResponseDto."""

from typing import Literal  # статус сброса

from pydantic import BaseModel  # модель данных


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ResetResponseDto(BaseModel):
    """Ответ POST /session/reset."""

    status: Literal["ok"] = "ok"  # всегда ok: сброс идемпотентен
