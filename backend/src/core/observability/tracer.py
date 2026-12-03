"""Интерфейс трассировки. Читать класс Tracer."""

from __future__ import annotations  # отложенные аннотации типов

from abc import ABC, abstractmethod  # абстрактный класс и абстрактный метод
from collections.abc import Mapping  # тип атрибутов спана
from contextlib import AbstractContextManager, nullcontext  # тип контекста и пустой контекст
from typing import Any  # тип значений атрибутов

from langchain_core.callbacks import BaseCallbackHandler  # тип callback-обработчика LangChain

from core.observability.trace_context import TraceContext  # метки трассы


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class Tracer(ABC):
    """Контракт бэкенда трассировки: Phoenix, пустой и другие."""

    # ГЛАВНЫЙ МЕТОД: включить трассировку (один раз при старте).
    @abstractmethod  # каждый бэкенд обязан реализовать
    def enable(self) -> None:
        """Подключить бэкенд: инструментация, соединение."""

    # ДЕТАЛИ: необязательные точки расширения (по умолчанию ничего не делают).
    def context(self, trace_marks: TraceContext) -> AbstractContextManager[Any]:
        """Метки трассы (сессия, пользователь, теги) на время блока with."""
        return nullcontext()  # по умолчанию меток нет

    def span(self, name: str, attributes: Mapping[str, Any] | None = None) -> AbstractContextManager[Any]:
        """Свой шаг в трассе на время блока with (загрузка, чанкование, поиск)."""
        return nullcontext()  # по умолчанию шаг не записывается

    def annotate(self, attributes: Mapping[str, Any]) -> None:
        """Дописать атрибуты в текущий шаг (например, число чанков)."""
        return None  # по умолчанию ничего не делаем

    def callbacks(self) -> list[BaseCallbackHandler]:
        """Callbacks для вызова модели (по умолчанию нет)."""
        return []  # по умолчанию callbacks нет

    def flush(self) -> None:
        """Дослать буфер перед выходом (по умолчанию ничего)."""
        return None  # по умолчанию ничего не делаем
