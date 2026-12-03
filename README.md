# RAG-чат с агентом и историей сессии

Пользователь задаёт вопрос в браузере, backend ищет ответ в документе `КЦ.docx` через RAG-агента и возвращает `answer` + `steps`. История пар «вопрос — ответ — шаги» хранится на сервере по `session_id` и восстанавливается после перезагрузки страницы.

## Логика (поток)

1. `docker compose up` → образы `backend` + `frontend`; backend при старте индексирует `КЦ.docx` (Docling → чанки → эмбеддинги → векторное хранилище в памяти).
2. Браузер (`frontend`, nginx: статика + прокси `/api`) → `page/ChatPage` → `useChatPage`.
3. `POST /api/chat` → `ChatRoutes` → `ChatService` → `RagAgent` (LangGraph: решает вызвать `search_document` 0..N раз) → ответ + шаги.
4. `SessionStore` (SQLite `.state/history.sqlite3`) пишет пару только при успехе; `GET /session/history` отдаёт ленту после reload.
5. Трассы — в Phoenix/Langfuse по флагам, логи с `trace_id`.

Папки: `backend/src/core` — переносимое, `backend/src/app` — приложение, `frontend/src` — слои react, `scripts` — живой прогон.

## Запуск одной командой

```bash
cp .env.example .env       # заполнить OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL, EMBEDDING_MODEL
docker compose up --build
```

Первый запуск собирает образы и индексирует документ при старте backend: 20–120 секунд. Готовность:

```bash
docker compose ps
curl -fsS http://localhost:8000/health            # живой процесс
curl -fsS http://localhost:8000/health/readiness  # история отвечает, иначе 503
curl -fsS http://localhost:8080/ > /dev/null
```

Открыть:

- чат — <http://localhost:8080>
- API и Swagger — <http://localhost:8000/docs>
- Phoenix — <http://localhost:6006> при `PHOENIX_ENABLE=true`
- Langfuse — <http://localhost:3000> при `LANGFUSE_ENABLE=true` (admin@local.dev / admin12345)

Остановка:

```bash
docker compose down
```

## Порты

| Порт | Что |
|------|-----|
| 8080 | frontend (nginx: SPA + proxy `/api` → backend) |
| 8000 | backend (API и `/docs`, отладочно) |
| 6006 | Phoenix, если включён |
| 3000 | Langfuse, если включён |

## Флаги в `.env`

```dotenv
PHOENIX_ENABLE=false     # true: поднять Phoenix и слать туда трассы
LANGFUSE_ENABLE=false    # true: поднять Langfuse и слать туда трассы
```

Флаги читают и `docker-compose.yml` (через `include`), и backend. Один `.env` в корне — источник для обоих.

## История сессии

- Клиент хранит `session_id` в `localStorage`; backend сам подставляет последние 30 сообщений (15 пар) в контекст агента.
- Пара сохраняется только при успешном ответе; шаги сохраняются вместе с ней и видны после перезагрузки.
- `docker compose restart backend` — история сохраняется (SQLite-файл внутри контейнера).
- `docker compose down` + `up` — контейнер создаётся заново, история прошлых сессий очищается.
- «Новый чат» создаёт новый `session_id` и сбрасывает старую сессию через `POST /session/reset`.

## Проверки

Одна команда из корня — линтеры, типы, тесты с покрытием, e2e и аудит зависимостей:

```bash
make check          # то же, что гоняет CI
make check-fast     # без e2e и аудита — для быстрых итераций
make smoke          # живой прогон compose: ответ агента, история после restart, очистка после down + up
```

Что внутри: `ruff` + `ruff format --check` + `mypy --strict` + `pytest` (покрытие ≥ 80%) в `backend`, `eslint` + `tsc` + `vitest` в `frontend`, Playwright e2e (dev-сервер поднимает сам), `pip-audit` и `npm audit`.

## Диагностика

```bash
docker compose logs -f backend      # индексация документа и шаги агента
docker compose exec backend ls .state   # файл истории на месте
```

- `/health/readiness` отвечает 503 — история недоступна: смотреть `docker compose logs backend` (путь `SESSION_DB_PATH`, права на `.state`).
- Пустая история после `down` + `up` — ожидаемо: SQLite-файл живёт внутри контейнера.
- Чанки документа для чтения глазами лежат в контейнере: `docker compose cp backend:/app/.artifacts ./artifacts`.
