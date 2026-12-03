import logging
from collections.abc import Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler

from core.config import Settings
from core.observability import (
    CompositeTracer,
    LogConfigurator,
    NoopTracer,
    TraceContext,
    Tracer,
    TracerFactory,
)
from core.observability.langfuse_tracer import LangfuseTracer
from core.observability.phoenix_tracer import PhoenixTracer
from core.observability.trace_id_log_filter import TraceIdLogFilter


class RecordingTracer(Tracer):
    """Трассировщик-заглушка: пишет все вызовы в журнал."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    def enable(self) -> None:
        self.calls.append(("enable", None))

    def context(self, trace_marks: TraceContext) -> AbstractContextManager[Any]:
        self.calls.append(("context", trace_marks))
        return self._manager()

    def span(self, name: str, attributes: Mapping[str, Any] | None = None) -> AbstractContextManager[Any]:
        self.calls.append(("span", (name, attributes)))
        return self._manager()

    def annotate(self, attributes: Mapping[str, Any]) -> None:
        self.calls.append(("annotate", attributes))

    def callbacks(self) -> list[BaseCallbackHandler]:
        self.calls.append(("callbacks", None))
        return []

    def flush(self) -> None:
        self.calls.append(("flush", None))

    @contextmanager
    def _manager(self) -> Iterator[None]:
        self.calls.append(("enter", None))
        yield
        self.calls.append(("exit", None))


def names(calls: list[tuple[str, Any]]) -> list[str]:
    return [name for name, _ in calls]


def test_factory_returns_noop_when_tracing_disabled() -> None:
    assert isinstance(TracerFactory.create(Settings(TRACING_ENABLED=False, PHOENIX_ENABLE=True)), NoopTracer)


def test_factory_returns_noop_when_no_backend_enabled() -> None:
    settings = Settings(TRACING_ENABLED=True, PHOENIX_ENABLE=False, LANGFUSE_ENABLE=False)

    assert isinstance(TracerFactory.create(settings), NoopTracer)


def test_factory_returns_single_backend_as_is() -> None:
    settings = Settings(TRACING_ENABLED=True, PHOENIX_ENABLE=True, LANGFUSE_ENABLE=False)

    assert isinstance(TracerFactory.create(settings), PhoenixTracer)


def test_factory_combines_all_enabled_backends() -> None:
    settings = Settings(TRACING_ENABLED=True, PHOENIX_ENABLE=True, LANGFUSE_ENABLE=True)

    tracer = TracerFactory.create(settings)

    assert isinstance(tracer, CompositeTracer)
    assert len(tracer.callbacks()) == 1  # только Langfuse даёт handler графа


def test_composite_tracer_forwards_every_call_to_all_backends() -> None:
    first, second = RecordingTracer(), RecordingTracer()
    tracer = CompositeTracer([first, second])

    tracer.enable()
    with tracer.context(TraceContext(session_id="s1")), tracer.span("rag.chunking", {"rag.source": "КЦ.docx"}):
        tracer.annotate({"rag.chunks.count": 2})
    tracer.callbacks()
    tracer.flush()

    assert names(first.calls) == ["context", "enter", "span", "enter", "annotate", "exit", "exit", "callbacks"]  # enable() и flush() зовутся у базового Tracer — их в журнале нет
    assert first.calls == second.calls


def test_langfuse_tracer_maps_settings_to_environment() -> None:
    settings = Settings(LANGFUSE_PUBLIC_KEY="pub", LANGFUSE_SECRET_KEY="sec", LANGFUSE_BASE_URL="http://langfuse:3000", TRACE_BATCH=False)

    env = LangfuseTracer(settings)._env()

    assert env["LANGFUSE_PUBLIC_KEY"] == "pub"
    assert env["LANGFUSE_SECRET_KEY"] == "sec"
    assert env["LANGFUSE_BASE_URL"] == "http://langfuse:3000"
    assert env["LANGFUSE_FLUSH_AT"] == "1"


def test_langfuse_tracer_omits_flush_hints_in_batch_mode() -> None:
    env = LangfuseTracer(Settings(LANGFUSE_PUBLIC_KEY="pub", LANGFUSE_SECRET_KEY="sec", TRACE_BATCH=True))._env()

    assert "LANGFUSE_FLUSH_AT" not in env


def test_langfuse_tracer_keeps_only_filled_metadata() -> None:
    tracer = LangfuseTracer(Settings())
    marks = TraceContext(session_id="s1", metadata={"пусто": "", "страница": 2}, prompt_template_version="v1")

    assert tracer._metadata(marks) == {"страница": "2", "prompt_template_version": "v1"}


def test_langfuse_tracer_returns_none_for_empty_metadata() -> None:
    assert LangfuseTracer(Settings())._metadata(TraceContext()) is None


def test_phoenix_tracer_skips_span_before_enable() -> None:
    tracer = PhoenixTracer(Settings())

    with tracer.span("шаг"):
        pass

    tracer.flush()  # провайдера нет — ничего не делаем


def test_phoenix_tracer_marks_span_kind() -> None:
    tracer = PhoenixTracer(Settings())

    assert tracer._span_attributes({"rag.source": "КЦ.docx"}) == {"openinference.span.kind": "CHAIN", "rag.source": "КЦ.docx"}
    assert tracer._span_attributes(None) == {"openinference.span.kind": "CHAIN"}


def test_log_configurator_quiets_noisy_loggers() -> None:
    LogConfigurator().configure("INFO")

    assert logging.getLogger("httpx").level == logging.WARNING


def test_log_configurator_keeps_noisy_loggers_in_debug() -> None:
    logging.getLogger("httpx").setLevel(logging.NOTSET)

    LogConfigurator().configure("DEBUG")

    assert logging.getLogger("httpx").level == logging.NOTSET


def record() -> logging.LogRecord:
    """Запись лога как от настоящего логгера."""
    return logging.LogRecord(name="test", level=logging.INFO, pathname=__file__, lineno=1, msg="сообщение", args=(), exc_info=None)


def test_trace_id_filter_stamps_record() -> None:
    log_record = record()

    assert TraceIdLogFilter().filter(log_record) is True
    assert log_record.trace_id == "-"
