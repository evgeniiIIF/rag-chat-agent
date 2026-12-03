# План реализации: чат с RAG-агентом

**Ветка**: `001-rag-chat-session` · **Статус**: реализовано (см. `tasks.md`)

## Технологии

- Backend: Python 3.12, FastAPI, LangGraph/LangChain, Docling + `langchain_docling`, Chroma не нужен — векторное хранилище в памяти, SQLite для истории, pydantic-settings; пакетный менеджер `uv`.
- Frontend: React 18, Vite 7, TypeScript strict, zod 4, TanStack Query, Tailwind, Vitest + Playwright.
- Инфра: Docker Compose (`docker-compose.yml`), nginx для статики и прокси `/api`, Phoenix/Langfuse по флагам.
- Наблюдаемость: `Tracer` (порт) → Noop / Phoenix / Langfuse / Composite.

## Структура

```text
backend/src/core/   переносимое: config, llm, observability, rag, agent, history
backend/src/app/    FastAPI, ChatService, документ и промпт КЦ
frontend/src/       app → pages → features/components → shared
specs/              spec, plan, tasks, data-model, quickstart, contracts
```

Правило зависимости: `app → core`, слои фронтенда — только вниз.

## Ключевые решения

1. **RAG на готовых пакетах**: Docling + `HierarchicalChunker` + `create_agent` + `create_retriever_tool`; своего кода — только склейка заголовков и печать шагов.
2. **Индекс в памяти на старте**: документ один (КЦ), переиндексация ≈ секунды; ошибка индексации валит старт, а не выдаёт пустые ответы.
3. **История на сервере**: пары «вопрос — ответ — шаги» в SQLite, TTL 24 ч, в обработку идут 30 последних сообщений; запись только при успехе.
4. **Тонкие роуты**: DTO на границе, `StoreUnavailableError` → 503, прочие сбои агента → 502 без внутренних деталей.
5. **Один `.env` в корне**: backend и compose читают его же; трассировка включается флагами, без правок кода.

## Проверка

- `make check` — линтеры, типы, unit/api-тесты, покрытие backend ≥ 80 %.
- `make smoke` — поднятие compose и живой вопрос к агенту.
