"""Тело запроса /chat. Читать класс ChatRequest."""

from typing import Annotated  # составной тип с ограничениями

from pydantic import BaseModel, StringConstraints  # модель данных и строковые ограничения

from core.config import get_settings  # настройки: лимит вопроса берём из env

QUESTION_MAX_CHARS = get_settings().message_max_chars  # MESSAGE_MAX_CHARS: единственный источник лимита
SESSION_ID_PATTERN = r"^[A-Za-z0-9_-]+$"  # формат id сессии: один на запрос /chat и на query истории
Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=QUESTION_MAX_CHARS)]  # вопрос после trim
SessionId = Annotated[str, StringConstraints(min_length=1, max_length=64, pattern=SESSION_ID_PATTERN)]  # id сессии


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    """Вопрос пользователя и метки для трассировки."""

    question: Question  # вопрос по документу, 1..QUESTION_MAX_CHARS символов после trim
    session_id: SessionId  # обязательная сессия диалога
    user_id: str = ""  # пользователь, необязателен и нужен только трассировке
