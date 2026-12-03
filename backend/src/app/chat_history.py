"""DTO истории сессии. Читать классы HistoryMessage, ChatHistory и ResetResponse."""

from typing import Literal  # статус сброса

from pydantic import BaseModel  # модель данных


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class HistoryMessage(BaseModel):
    """Реплика истории в API: роль, текст и шаги ответа (граница, не домен)."""

    role: Literal["user", "assistant"]  # кто говорит
    content: str  # текст реплики
    steps: list[str]  # шаги ответа; у вопроса пусто


class ChatHistory(BaseModel):
    """Ответ GET /session/history."""

    session_id: str  # эхо запроса
    messages: list[HistoryMessage]  # хронологический порядок


class ResetResponse(BaseModel):
    """Ответ POST /session/reset."""

    status: Literal["ok"] = "ok"  # всегда ok: сброс идемпотентен
