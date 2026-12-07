# core

Переносимые блоки LLM-приложения: настройки, модель, трассировка, RAG, агент, домен истории.

## Логика

1. Что делает — даёт приложению готовые узлы: настройки из `.env`, чат-модель, трассировку, индексацию документа, агента и доменную реплику с портом истории.
2. Entry point — `config.py:get_settings()` для настроек, дальше `rag.RagIndexer.index()` и `agent.RagAgent.ask()`.
3. Вход → Выход:
   - вход: `.env` (читается один раз за процесс, `get_settings` кеширован), документ, вопрос и история;
   - выход: `Settings`, `Tracer`, `VectorStore`, `AgentResult`, `ChatTurn`.
4. Цепочка вызовов:
   1. `config.get_settings()` — единственное чтение env/.env, синглтон на процесс, fail-fast по типам.
   2. `observability.TracerFactory.create()` + `enable()` — бэкенды трассировки по флагам.
   3. `rag.RagIndexer.index(документ)` — нарезка, эмбеддинги, векторное хранилище.
   4. `agent.RagAgent.ask(вопрос, история)` — граф «модель ↔ инструмент поиска», шаги и ответ.
   5. `history.ChatTurn` / `history.SessionRepository` — домен и порт истории; SQLite-реализация живёт в `app/repositories`.
5. Файлы:
   - `config.py` — `Settings` и `get_settings`: единственное место чтения env.
   - `llm/` — сборка чат-модели, см. `llm/README.md`.
   - `observability/` — трассировка и логи с trace_id, см. `observability/README.md`.
   - `rag/` — загрузка документа (Docling), склейка заголовков, эмбеддинги, хранилище.
   - `agent/` — LangGraph-агент, инструмент поиска, читаемые шаги, контекст диалога.
   - `history/` — реплика `ChatTurn` и порт хранилища.
   - `__init__.py` — публичный интерфейс пакета.

Почему так: `core` не импортирует `app` (зависимость только `app → core`), поэтому копируется в другой проект целиком — Clean Architecture, зависимости внутрь.
