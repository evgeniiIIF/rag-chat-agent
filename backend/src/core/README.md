# core

Переносимые блоки LLM-приложения: настройки, модель, трассировка, RAG, агент, история.

## Логика (граф)

```text
Старт процесса
 ├─ `config.get_settings()` — единственное чтение env/.env, синглтон
 ├─ `observability.TracerFactory.create()` → `enable()`
 └─ `rag.RagIndexer.index(документ)` → `agent.RagAgent`

Один запрос
 `app` → `agent.RagAgent.ask(вопрос, история)` → `agent` + `history`
```

Почему так: `core` не импортирует `app` — перенос в другой проект без правок (Clean Architecture, зависимости внутрь).

## Папки

- `config.py` — pydantic-settings, алиасы из .env, fail-fast по типам.
- `llm/` — сборка чат-модели.
- `observability/` — трассировка (Phoenix, Langfuse) и логи с trace_id.
- `rag/` — загрузка (Docling), склейка заголовков, эмбеддинги, векторное хранилище.
- `agent/` — LangGraph-агент, инструмент поиска, читаемые шаги, контекст диалога.
- `history/` — пары «вопрос — ответ — шаги» в SQLite (см. `history/README.md`).
