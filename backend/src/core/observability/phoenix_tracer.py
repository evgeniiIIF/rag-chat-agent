"""Трассировка в Phoenix через OpenTelemetry. Читать класс PhoenixTracer."""

from __future__ import annotations  # отложенные аннотации типов

from collections.abc import Mapping  # тип атрибутов спана
from contextlib import AbstractContextManager, nullcontext  # тип контекста и пустой контекст
from typing import Any  # тип значений атрибутов

from openinference.instrumentation import TraceConfig, using_attributes  # приватность трасс и метки трасс
from openinference.instrumentation.langchain import LangChainInstrumentor  # автотрассировка LangChain
from opentelemetry import trace  # доступ к текущему спану
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter  # отправка трасс по OTLP/HTTP
from opentelemetry.sdk.resources import Resource  # атрибуты процесса (имя проекта)
from opentelemetry.sdk.trace import SpanProcessor, TracerProvider  # провайдер трасс и обработчик спанов
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor  # отправка пачками или сразу

from core.config import Settings  # настройки приложения
from core.observability.trace_context import TraceContext  # метки трассы
from core.observability.tracer import Tracer  # интерфейс трассировщика


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class PhoenixTracer(Tracer):
    """Отправляет трассы всех вызовов LangChain и своих шагов в Phoenix по OTLP/HTTP."""

    # ГЛАВНЫЙ МЕТОД: собрать провайдер OTel -> включить инструментацию LangChain.
    def enable(self) -> None:
        """Включить автоматическую трассировку LangChain."""
        self._instrument(self._build_provider())  # провайдер -> инструментация

    def __init__(self, settings: Settings) -> None:
        """Запомнить настройки; провайдер создаётся в enable()."""
        self._settings = settings  # настройки приложения
        self._provider: TracerProvider | None = None  # провайдер появится после enable()

    def context(self, trace_marks: TraceContext) -> AbstractContextManager[Any]:
        """Метки трассы попадают во все спаны внутри блока with."""
        return using_attributes(**trace_marks.as_dict())  # сессия, пользователь, теги, версия промпта

    def span(self, name: str, attributes: Mapping[str, Any] | None = None) -> AbstractContextManager[Any]:
        """Свой шаг: родитель для спанов LangChain внутри блока with."""
        if self._provider is None:  # трассировка не включена?
            return nullcontext()  # шаг не записываем
        return self._provider.get_tracer("core").start_as_current_span(name, attributes=self._span_attributes(attributes))  # новый спан

    def annotate(self, attributes: Mapping[str, Any]) -> None:
        """Дописать атрибуты в текущий спан."""
        trace.get_current_span().set_attributes(dict(attributes))  # атрибуты в активный спан

    def flush(self) -> None:
        """Дослать неотправленные трассы."""
        if self._provider is not None:  # трассировка была включена?
            self._provider.force_flush()  # отправить всё накопленное

    # ДЕТАЛИ: ниже фасада.
    def _build_provider(self) -> TracerProvider:
        """Провайдер OTel: проект Phoenix задаётся атрибутом ресурса."""
        resource = Resource.create({"openinference.project.name": self._settings.phoenix_project_name})  # проект в Phoenix
        provider = TracerProvider(resource=resource)  # провайдер трасс
        exporter = OTLPSpanExporter(endpoint=self._settings.phoenix_collector_endpoint)  # куда отправлять
        provider.add_span_processor(self._processor(exporter))  # как отправлять: сразу или пачками
        return provider  # готовый провайдер

    def _processor(self, exporter: OTLPSpanExporter) -> SpanProcessor:
        """Пачками (прод) или сразу (отладка) — по TRACE_BATCH."""
        return BatchSpanProcessor(exporter) if self._settings.trace_batch else SimpleSpanProcessor(exporter)  # выбор режима

    def _span_attributes(self, attributes: Mapping[str, Any] | None) -> dict[str, Any]:
        """Тип спана для Phoenix плюс свои атрибуты."""
        return {"openinference.span.kind": "CHAIN", **(attributes or {})}  # CHAIN: обычный шаг цепочки

    def _trace_config(self) -> TraceConfig:
        """Что скрывать в трассах: по TRACE_HIDE_INPUTS и TRACE_HIDE_OUTPUTS."""
        return TraceConfig(hide_inputs=self._settings.trace_hide_inputs, hide_outputs=self._settings.trace_hide_outputs)  # приватность

    def _instrument(self, provider: TracerProvider) -> None:
        """Запомнить провайдер и включить трассировку LangChain."""
        self._provider = provider  # нужен для span() и flush()
        LangChainInstrumentor().instrument(tracer_provider=provider, config=self._trace_config())  # трассировать все вызовы LangChain
