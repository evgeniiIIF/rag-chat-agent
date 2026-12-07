"""Тело запроса /chat. Читать класс ChatRequestDto."""

from typing import Annotated, Final  # составной тип и константа

from pydantic import BaseModel, StringConstraints  # модель данных и ограничения строки

from app.dto.session_id_dto import SessionIdDto  # id сессии приходит из общего типа

QUESTION_MAX_CHARS: Final = 2000  # лимит вопроса: это лимит протокола, его же держит фронт
USER_ID_MAX_LENGTH: Final = 128  # длина id пользователя

QuestionDto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=QUESTION_MAX_CHARS)]  # вопрос после trim
UserIdDto = Annotated[str, StringConstraints(max_length=USER_ID_MAX_LENGTH)]  # пользователь нужен только трассировке


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ChatRequestDto(BaseModel):
    """Вопрос пользователя и метки для трассировки."""

    question: QuestionDto  # вопрос по документу, 1..QUESTION_MAX_CHARS символов после trim
    session_id: SessionIdDto  # обязательная сессия диалога
    user_id: UserIdDto = ""  # необязательный пользователь для трассировки
