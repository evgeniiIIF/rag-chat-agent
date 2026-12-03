"""Добавляет trace_id в записи лога. Читать класс TraceIdLogFilter."""

from __future__ import annotations  # отложенные аннотации типов

import logging  # стандартный фильтр логов


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class TraceIdLogFilter(logging.Filter):
    """Ставит в каждую запись лога trace_id текущей трассы (или дефис)."""

    # ГЛАВНЫЙ МЕТОД: пометить запись и пропустить её.
    def filter(self, record: logging.LogRecord) -> bool:
        """Дописать trace_id в запись лога."""
        return self._stamp(record)  # пометить запись и пропустить

    # ДЕТАЛИ: ниже фасада.
    def _stamp(self, record: logging.LogRecord) -> bool:
        """Записать trace_id в поле записи."""
        record.trace_id = self._current_trace_id()  # поле для формата лога
        return True  # запись всегда пропускаем

    def _current_trace_id(self) -> str:
        """trace_id активного спана или дефис, если трассировки нет."""
        try:  # пакет opentelemetry может быть не установлен
            from opentelemetry import trace  # импорт здесь: пакет необязательный
        except ImportError:  # пакета нет
            return "-"  # трассировки нет
        context = trace.get_current_span().get_span_context()  # контекст активного спана
        return format(context.trace_id, "032x") if context.is_valid else "-"  # hex trace_id либо дефис
