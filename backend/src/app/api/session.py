"""Маршруты истории сессии. Читать функции read_history и reset_session."""

from typing import Annotated  # тип query-параметра

from fastapi import APIRouter, Depends, Query  # роутер, DI и query

from app.dependencies import get_session_store  # хранилище истории
from app.dto.chat_history_dto import ChatHistoryDto  # ответ истории
from app.dto.history_message_dto import HistoryMessageDto  # реплика истории
from app.dto.reset_response_dto import ResetResponseDto  # ответ сброса
from app.dto.session_id_dto import SESSION_ID_MAX_LENGTH, SESSION_ID_PATTERN  # формат id сессии
from app.repositories import SessionStore  # тип зависимости

SessionQuery = Annotated[str, Query(min_length=1, max_length=SESSION_ID_MAX_LENGTH, pattern=SESSION_ID_PATTERN)]  # та же маска, что у ChatRequestDto

router = APIRouter()  # маршруты истории


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
@router.get("/session/history", response_model=ChatHistoryDto)
def read_history(store: Annotated[SessionStore, Depends(get_session_store)], session_id: SessionQuery) -> ChatHistoryDto:
    """Вернуть историю сессии в хронологическом порядке."""
    turns = store.history(session_id)  # реплики из SQLite
    messages = [HistoryMessageDto(role=turn.role, content=turn.content, steps=turn.steps) for turn in turns]  # домен -> DTO
    return ChatHistoryDto(session_id=session_id, messages=messages)  # ответ API


@router.post("/session/reset", response_model=ResetResponseDto)
def reset_session(store: Annotated[SessionStore, Depends(get_session_store)], session_id: SessionQuery) -> ResetResponseDto:
    """Удалить историю сессии; неизвестная сессия тоже ok."""
    store.reset(session_id)  # идемпотентное удаление
    return ResetResponseDto()  # всегда ok
