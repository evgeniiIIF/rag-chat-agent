# core/observability

Трассировка (Phoenix, Langfuse) и логи с trace_id.

## Логика (граф)

```text
`TracerFactory.create(settings)`
 ├─ `TRACING_ENABLED=false` → `NoopTracer` (ничего не пишет)
 ├─ один флаг → сам бэкенд
 └─ оба флага → `CompositeTracer` (каждый вызов уходит во все бэкенды, `ExitStack` закрывает контексты в обратном порядке)
```

Контракт `Tracer` (порт DIP) — `enable`, `context`, `span`, `annotate`, `callbacks`, `flush`; реализации:
- `PhoenixTracer` — OTel + `LangChainInstrumentor`, приватность через `TraceConfig(TRACE_HIDE_INPUTS, TRACE_HIDE_OUTPUTS)`, пачками или сразу по `TRACE_BATCH`.
- `LangfuseTracer` — `get_client()`, `propagate_attributes` для меток, `CallbackHandler` строит граф LangGraph; недоступность — предупреждение в лог, не падение.
- `NoopTracer` — заглушка.

Импорт Phoenix/Langfuse ленивый (`tracer_factory._phoenix/_langfuse`): без пакета и без флага приложение работает.

Логи: `LogConfigurator.configure(level)` — единый формат с `[trace=...]`, шумные библиотеки (`docling`, `httpx`, `openai`, ...) приглушены до WARNING, кроме DEBUG. `TraceIdLogFilter` берёт trace_id текущего спана, без OTel пишет `-`.

## Файлы

- `tracer.py` — порт `Tracer`.
- `tracer_factory.py` — выбор по флагам.
- `composite_tracer.py` / `noop_tracer.py` / `phoenix_tracer.py` / `langfuse_tracer.py` — реализации.
- `trace_context.py` — `TraceContext`: сессия, пользователь, теги, метаданные, версия промпта.
- `log_configurator.py` / `trace_id_log_filter.py` — логи.
