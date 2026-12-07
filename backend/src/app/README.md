# app

Слой приложения: FastAPI, роуты, сценарий чата, история в SQLite и всё, что специфично для КЦ.

## Логика

1. Что делает — собирает FastAPI-приложение: читает `Settings` из `.env`, индексирует `data/КЦ.docx`, строит агента и обслуживает `/chat`, `/session/*`, `/health`, `/health/readiness`.
2. Entry point — `main.py:app = create_app()`, дальше uvicorn `app.main:app`.
3. Вход → Выход:
   - вход: HTTP-запросы (JSON и query), `Settings` из `.env`;
   - выход: JSON-ответы и записи в SQLite `.state/history.sqlite3`;
   - конфигурация: `.env` читается один раз при старте приложения (`create_app._start`), не при `docker build`; лимит вопроса — не env, а константа протокола `dto/chat_request_dto.py:QUESTION_MAX_CHARS` (2000), его же держит фронт.
4. Цепочка вызовов:
   1. `create_app()` — `FastAPI(lifespan=...)` плюс `api.api_router` со всеми маршрутами.
   2. `lifespan` — `asyncio.to_thread(_start, app)`: индексация документа, SQLite и сеть не блокируют event loop.
   3. `_start` — `LogConfigurator.configure`, `_tracer`, `_session_store`, `create_kc_agent`, `ChatService`; всё складывается в `Dependencies` и `app.state.dependencies`.
   4. Маршруты получают зависимости через `dependencies.get_*` и `Depends`; сам `app.state` читает только `get_dependencies`.
   5. `POST /chat` — `ChatService.ask`; `StoreUnavailableError` → 503, `AgentFailedError` → 502.
   6. Остановка — `tracer.flush()` тоже в отдельном потоке.
5. Файлы:
   - `main.py` — точка входа для uvicorn.
   - `create_app.py` — `create_app`, `lifespan` и сборка зависимостей при старте.
   - `dependencies.py` — `Dependencies` и провайдеры `get_*` для `Depends`.
   - `kc_agent.py` — `create_kc_agent`: документ, промпт, имя и описание инструмента (единственное место, специфичное для КЦ).
   - `data/КЦ.docx` — документ для индексации.
   - `api/` — тонкие роутеры, см. `api/README.md`.
   - `dto/` — DTO границы (`*Dto` / `*_dto.py`), см. `dto/README.md`.
   - `services/` — сценарии, см. `services/README.md`.
   - `repositories/` — SQLite-история, см. `repositories/README.md`.

Почему так: имена и связи слоёв — канон FastAPI из `rules/fastapi.md` (api → services → repositories, DTO отдельно), поэтому роуты тонкие, бизнес-логики и SQL в них нет; сборка — функции, а не классы-фабрики: `create_app()` и `create_kc_agent()` вызываются один раз, состояние в объекты-фабрики заворачивать не нужно (KISS, `rules/architecture.md`).
