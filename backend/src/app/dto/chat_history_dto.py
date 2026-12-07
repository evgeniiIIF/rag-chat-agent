"""Ответ GET /session/history. Читать класс ChatHistoryDto."""

from pydantic import BaseModel  # модель данных

from app.dto.history_message_dto import HistoryMessageDto  # реплика истории


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ChatHistoryDto(BaseModel):
    """Ответ GET /session/history."""

    session_id: str  # эхо запроса
    messages: list[HistoryMessageDto]  # хронологический порядок
