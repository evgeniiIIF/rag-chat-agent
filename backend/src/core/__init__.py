"""core: переносимые блоки LLM-приложения: настройки, модель, трассировка, RAG, агент."""

from core.config import Settings, get_settings  # настройки приложения
from core.observability import CompositeTracer, LogConfigurator, NoopTracer, TraceContext, Tracer, TracerFactory  # трассировка и логи

__all__ = ["CompositeTracer", "LogConfigurator", "NoopTracer", "Settings", "TraceContext", "Tracer", "TracerFactory", "get_settings"]  # публичный интерфейс пакета
