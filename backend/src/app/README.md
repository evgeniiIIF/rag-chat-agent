# app

Приложение: FastAPI, сценарий чата, документ и промпт КЦ.

## Логика (граф)

```text
`main.app = AppFactory.create()`
 ├─ `_with_routes` → `ChatRoutes().router()`: `POST /chat`, `GET /session/history`, `POST /session/reset`, `GET /health`, `GET /health/readiness`
 └─ `_lifespan` — старт
     ├─ `LogConfigurator().configure(LOG_LEVEL)`
     ├─ `TracerFactory.create().enable()` → `app.state.tracer`
     ├─ `SessionStore(...)` + `purge_expired()` → `app.state.session_store`
     ├─ `KcAgentBuilder.build()`: `RagIndexer.index(КЦ.docx)` → инструмент → `RagAgent`, схема в `.artifacts/agent_graph.md`
     └─ `ChatService(agent, store)` → `app.state.chat_service`
   остановка: `tracer.flush()`
```

Запрос `POST /chat`

```text
`ChatRequest` (pydantic: вопрос 1..MESSAGE_MAX_CHARS после trim, `session_id` по маске) → `ChatRoutes._chat`
 ├─ `tracer.context(TraceContext(session, user, tags=["api"]))` + `span("api.chat")`
 ├─ `ChatService.ask` → `SessionStore.history` → `RagAgent.ask` → `SessionStore.append` (только при успехе)
 ├─ `StoreUnavailableError` → 503 «История недоступна»
 └─ прочие исключения → 502 «Агент не смог ответить» (детали не отдаём наружу)
```

Почему так: роуты тонкие (валидация + вызов сервиса), бизнес-логики и SQL в них нет; DTO (`chat_request`, `chat_response`, `chat_history`) — только на границе, домен (`core.history.ChatTurn`) от pydantic не зависит.

## Файлы

- `app_factory.py` — `AppFactory`: сборка приложения и lifespan.
- `chat_routes.py` — `ChatRoutes`: маршруты, коды 502/503, healthcheck.
- `chat_service.py` — `ChatService.ask`: история → агент → сохранение пары.
- `chat_request.py` / `chat_response.py` / `chat_history.py` — DTO и лимиты (`SESSION_ID_PATTERN`, `QUESTION_MAX_CHARS`).
- `kc_agent_builder.py` — `KcAgentBuilder`: документ, промпт, имя и описание инструмента (единственное место, специфичное для КЦ).
- `main.py` — точка входа `uvicorn app.main:app`.
- `data/КЦ.docx` — документ для индексации.
