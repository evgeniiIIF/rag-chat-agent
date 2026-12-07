"""Тип id сессии для API. Читать SessionIdDto."""

from typing import Annotated, Final  # составной тип и константа

from pydantic import StringConstraints  # ограничения строки прямо в схеме

SESSION_ID_PATTERN: Final = r"^[A-Za-z0-9_-]+$"  # маска id: латиница, цифры, _ и -
SESSION_ID_MAX_LENGTH: Final = 64  # длина id сессии

SessionIdDto = Annotated[str, StringConstraints(min_length=1, max_length=SESSION_ID_MAX_LENGTH, pattern=SESSION_ID_PATTERN)]  # id сессии на границе
