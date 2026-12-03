"""Одна реплика истории. Читать класс ChatTurn."""

from __future__ import annotations  # отложенные аннотации типов

from dataclasses import dataclass, field  # объект данных и список по умолчанию
from typing import Literal  # роль ограничена двумя значениями


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
@dataclass(frozen=True)  # реплика не меняется после создания
class ChatTurn:
    """Реплика диалога: роль, текст и шаги ответа."""

    role: Literal["user", "assistant"]  # кто говорит
    content: str  # текст реплики
    steps: list[str] = field(default_factory=list)  # шаги ответа; у вопроса пусто

    def __post_init__(self) -> None:
        """Проверить инварианты домена до записи в хранилище."""
        if self.role not in ("user", "assistant"):  # роль пришла извне
            raise ValueError(f"unknown role: {self.role}")
        if not self.content.strip():  # пустая реплика ломает историю
            raise ValueError("content must not be blank")
