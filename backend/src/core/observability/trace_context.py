"""Метки трассы. Читать класс TraceContext."""

from __future__ import annotations  # отложенные аннотации типов

from dataclasses import asdict, dataclass  # объект данных и его превращение в словарь
from typing import Any  # тип значений словаря


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
@dataclass(frozen=True)  # неизменяемый объект
class TraceContext:
    """Метки, по которым в Phoenix фильтруются трассы."""

    session_id: str = ""  # сессия: цепочка вызовов одного диалога
    user_id: str = ""  # пользователь
    tags: list[str] | None = None  # теги для фильтра
    metadata: dict[str, Any] | None = None  # любые свои данные
    prompt_template_version: str = ""  # версия промпта

    # ГЛАВНЫЙ МЕТОД: метки -> словарь для бэкенда трассировки.
    def as_dict(self) -> dict[str, Any]:
        """Все метки одним словарём."""
        return asdict(self)  # словарь меток
