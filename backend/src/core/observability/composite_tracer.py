"""Несколько трассировщиков сразу. Читать класс CompositeTracer."""

from __future__ import annotations  # отложенные аннотации типов

from collections.abc import Callable, Iterator, Mapping  # типы действий и атрибутов
from contextlib import AbstractContextManager, ExitStack, contextmanager  # объединение контекстов
from typing import Any  # тип значений атрибутов

from langchain_core.callbacks import BaseCallbackHandler  # тип callback-обработчика LangChain

from core.observability.trace_context import TraceContext  # метки трассы
from core.observability.tracer import Tracer  # интерфейс трассировщика


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class CompositeTracer(Tracer):
    """Раздаёт каждый вызов всем вложенным трассировщикам (например Phoenix и Langfuse)."""

    # ГЛАВНЫЙ МЕТОД: включить все вложенные трассировщики.
    def enable(self) -> None:
        """Включить трассировку везде."""
        self._each(lambda tracer: tracer.enable())  # именно экземпляр: базовый Tracer.enable — пустой abstractmethod

    def __init__(self, tracers: list[Tracer]) -> None:
        """Запомнить вложенные трассировщики."""
        self._tracers = tracers  # список трассировщиков

    def context(self, trace_marks: TraceContext) -> AbstractContextManager[Any]:
        """Метки трассы во всех бэкендах сразу."""
        return self._enter_all([tracer.context(trace_marks) for tracer in self._tracers])  # контексты всех бэкендов

    def span(self, name: str, attributes: Mapping[str, Any] | None = None) -> AbstractContextManager[Any]:
        """Один и тот же шаг во всех бэкендах."""
        return self._enter_all([tracer.span(name, attributes) for tracer in self._tracers])  # шаги всех бэкендов

    def annotate(self, attributes: Mapping[str, Any]) -> None:
        """Атрибуты в текущий шаг везде."""
        self._each(lambda tracer: tracer.annotate(attributes))  # у каждого вызвать annotate

    def callbacks(self) -> list[BaseCallbackHandler]:
        """Callbacks всех бэкендов одним списком."""
        return [callback for tracer in self._tracers for callback in tracer.callbacks()]  # объединить

    def flush(self) -> None:
        """Дослать буферы везде."""
        self._each(lambda tracer: tracer.flush())  # именно экземпляр: базовый Tracer.flush — no-op

    # ДЕТАЛИ: ниже фасада.
    def _each(self, action: Callable[[Tracer], None]) -> None:
        """Выполнить действие у каждого трассировщика."""
        for tracer in self._tracers:  # по всем трассировщикам
            action(tracer)  # действие

    @contextmanager
    def _enter_all(self, managers: list[AbstractContextManager[Any]]) -> Iterator[None]:
        """Войти во все контексты разом и выйти из них в обратном порядке."""
        with ExitStack() as stack:  # стек контекстов
            for context_manager in managers:  # по всем контекстам
                stack.enter_context(context_manager)  # войти
            yield  # тело блока with выполняется здесь
