"""Выбор трассировщика. Читать класс TracerFactory."""

from __future__ import annotations  # отложенные аннотации типов

from core.config import Settings  # настройки приложения
from core.observability.composite_tracer import CompositeTracer  # несколько бэкендов сразу
from core.observability.noop_tracer import NoopTracer  # пустая трассировка
from core.observability.tracer import Tracer  # интерфейс трассировщика


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class TracerFactory:
    """Собирает трассировщик из флагов PHOENIX_ENABLE и LANGFUSE_ENABLE. Бэкенды подключаются лениво."""

    # ГЛАВНЫЙ МЕТОД: настройки -> трассировщик.
    @staticmethod
    def create(settings: Settings) -> Tracer:
        """Выключено -> пустой; иначе все включённые бэкенды."""
        return TracerFactory._combined(settings) if settings.tracing_enabled else NoopTracer()  # по флагу TRACING_ENABLED

    # ДЕТАЛИ: ниже фасада.
    @staticmethod
    def _combined(settings: Settings) -> Tracer:
        """Один бэкенд как есть, несколько через CompositeTracer."""
        tracers = TracerFactory._enabled(settings)  # включённые бэкенды
        if not tracers:  # бэкендов нет
            return NoopTracer()  # трассировка пустая
        return tracers[0] if len(tracers) == 1 else CompositeTracer(tracers)  # один или составной

    @staticmethod
    def _enabled(settings: Settings) -> list[Tracer]:
        """Бэкенды, включённые флагами."""
        tracers: list[Tracer] = []  # список включённых
        if settings.phoenix_enable:  # флаг Phoenix
            tracers.append(TracerFactory._phoenix(settings))  # добавить Phoenix
        if settings.langfuse_enable:  # флаг Langfuse
            tracers.append(TracerFactory._langfuse(settings))  # добавить Langfuse
        return tracers  # список для сборки

    @staticmethod
    def _phoenix(settings: Settings) -> Tracer:
        """Phoenix: импорт здесь, чтобы без Phoenix модуль работал."""
        from core.observability.phoenix_tracer import PhoenixTracer  # ленивый импорт

        return PhoenixTracer(settings)  # трассировщик Phoenix

    @staticmethod
    def _langfuse(settings: Settings) -> Tracer:
        """Langfuse: импорт здесь, чтобы без Langfuse модуль работал."""
        from core.observability.langfuse_tracer import LangfuseTracer  # ленивый импорт

        return LangfuseTracer(settings)  # трассировщик Langfuse
