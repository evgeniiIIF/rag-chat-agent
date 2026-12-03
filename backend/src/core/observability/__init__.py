"""Пакет observability: трассировка и логи. Фасад — TracerFactory. Phoenix и Langfuse подключаются лениво."""

from core.observability.composite_tracer import CompositeTracer  # несколько бэкендов сразу
from core.observability.log_configurator import LogConfigurator  # логи с trace_id
from core.observability.noop_tracer import NoopTracer  # пустая трассировка
from core.observability.trace_context import TraceContext  # метки трассы
from core.observability.tracer import Tracer  # интерфейс трассировщика
from core.observability.tracer_factory import TracerFactory  # выбор трассировщика

__all__ = ["CompositeTracer", "LogConfigurator", "NoopTracer", "TraceContext", "Tracer", "TracerFactory"]  # публичный интерфейс пакета
