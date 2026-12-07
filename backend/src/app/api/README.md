# app/api

Слой входа: HTTP-роуты FastAPI. Про SQL и хранилища знают только тип зависимости.

## Логика

1. Что делает — принимает HTTP-запрос, валидирует его схемой, вызывает один сценарий и переводит доменные ошибки в коды ответа.
2. Entry point — `__init__.py:api_router`.
3. Вход → Выход:
   - вход: тело `ChatRequest` либо query `session_id` по маске `[A-Za-z0-9_-]{1,64}`;
   - выход: `ChatResponse`, `ChatHistory`, `ResetResponse`, `HealthResponse`;
   - ошибки: 422 — схема, 502 — `AgentFailedError`, 503 — `StoreUnavailableError`.
4. Цепочка вызовов:
   1. `api_router` — склеивает роутеры `chat`, `session`, `health`; порядок регистрации на смысл не влияет.
   2. `chat.ask_agent` — трасса `tracer.context + span("api.chat")`, затем `ChatService.ask`; ошибки маппятся в 502/503 через `errors.py`.
   3. `session.read_history` — `SessionStore.history`, доменные реплики → `HistoryMessage`.
   4. `session.reset_session` — `SessionStore.reset`; неизвестная сессия тоже `{"status": "ok"}`.
   5. `health.health` — без зависимостей; `health.readiness` — `SessionStore.ping()`, иначе 503.
   6. Зависимости приходят из `app.dependencies.get_*` через `Depends`: роут не читает `request.app.state`.
5. Файлы:
   - `chat.py` — `ask_agent`: `POST /chat`, метки трассы, коды 502/503.
   - `session.py` — `read_history` и `reset_session`, тип query `SessionQuery`.
   - `health.py` — `health` и `readiness`.
   - `errors.py` — тексты `detail` для 502/503 в одном месте.
   - `__init__.py` — сборка `api_router`.

Почему так: DI через `Depends` — канон FastAPI, а не сервис-локатор; HTTP-коды ставятся в одном слое, сценарии про HTTP не знают (`rules/architecture.md`).



<Сигнатура>
<Флоу, Цепочка, Ошибки>