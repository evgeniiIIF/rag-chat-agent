# backend

Шаблон проекта: LLM-агент по документу (RAG + LangGraph) за FastAPI, с трассировкой в Phoenix и Langfuse.
Новый проект: скопировать папку, переименовать, заменить документ и промпт в `src/app/kc_agent.py`.

## Запуск (всё в Docker)

Compose один и лежит в корне проекта (`docker-compose.yml`), он же подключает `infra/` по флагам из корневого `.env`.

    cd ..                                         # в корень проекта
    cp .env.example .env                          # заполнить ключи
    docker compose up -d --build                  # приложение + то, что включено флагами в .env
    docker compose down                           # остановить

API: http://localhost:8000/docs (при старте около 20 секунд идёт индексация документа). Проверки живости: `/health` (процесс жив) и `/health/readiness` (история отвечает, иначе 503).
После изменения кода: `docker compose up -d --build` из корня.

    curl -s -X POST http://localhost:8000/chat -H "Content-Type: application/json" \
      -d "{\"question\": \"Какая минимальная сумма долга?\", \"session_id\": \"s1\", \"user_id\": \"u1\"}"

Ответ: `{"answer": "...", "steps": [...]}`. Ошибка агента → 502.

## История сессии

История живёт на сервере: клиент присылает только `session_id`, последние 30 сообщений (15 пар) backend сам передаёт агенту. Пара «вопрос — ответ — шаги» сохраняется только при успешном ответе.

    GET  /session/history?session_id=s1     # реплики и шаги
    POST /session/reset?session_id=s1       # идемпотентный сброс

Данные лежат в SQLite `.state/history.sqlite3` внутри контейнера backend. `docker compose restart` и перезагрузка страницы историю сохраняют; `docker compose down` + `up` — очищают. TTL сессии 24 ч; лимит длины вопроса — 2000 символов, константа `QUESTION_MAX_CHARS` в `src/app/dto/chat_request_dto.py` (не env: это лимит протокола, его же держит фронт).

## Флаги в .env (только они)

    PHOENIX_ENABLE=true      Phoenix: контейнер и отправка трасс      UI http://localhost:6006
    LANGFUSE_ENABLE=true     Langfuse: контейнеры и отправка трасс    UI http://localhost:3000 (admin@local.dev / admin12345)

Флаг подставляется в путь файла: `infra/<инструмент>/true.yml` поднимает контейнеры, `false.yml` пустой.

## Без Docker (локальная разработка)

    uv sync
    set -a; . ../.env; set +a                      # единственный .env — в корне проекта
    uv run uvicorn app.main:app --reload           # адреса Phoenix и Langfuse из корневого .env; контейнер backend при этом остановить
    make check                                     # из корня: ruff, mypy --strict, pytest с покрытием, e2e, аудит

## Логика

1. Что делает — поднимает FastAPI-сервис с агентом по документу: вопрос → поиск по КЦ.docx → ответ с шагами, история сессии в SQLite.
2. Entry point — `uvicorn app.main:app`, то есть `app/main.py:create_app()`.
3. Вход → Выход:
   - вход: HTTP-запросы и `.env` (читается при старте приложения);
   - выход: JSON-ответы и файл `.state/history.sqlite3` внутри контейнера.
4. Цепочка вызовов:
   1. `create_app()` — приложение и маршруты `api_router`.
   2. `lifespan` — `_start`: логи с trace_id, трассировщик по флагам, `SessionStore` с очисткой истёкших сессий, `create_kc_agent` (документ → чанки → хранилище → инструмент → агент).
   3. `POST /chat` — `ChatService` → агент → ответ и шаги → запись пары в историю.
   4. `GET /session/history`, `POST /session/reset` — история по `session_id`.
   5. `/health` — процесс жив; `/health/readiness` — история отвечает.
5. Файлы:
   - `src/core/` — переносимые блоки, см. `src/core/README.md`.
   - `src/app/` — приложение и его слои, см. `src/app/README.md`.
   - `tests/` — unit- и API-тесты, см. `tests/README.md`.

## Структура

    src/core/               переносимые блоки (ничего не знают про КЦ)
      config.py             настройки из .env (LLM, RAG, история сессии, логи)
      llm/                  сборка чат-модели
      observability/        трассировка: Phoenix, Langfuse, оба сразу; логи с trace_id
      rag/                  загрузка (Docling), нарезка, эмбеддинги, индексация
      agent/                агент LangGraph, инструмент поиска, вывод шагов, контекст диалога
      history/              реплика истории и порт хранилища (реализация — в app/repositories)
    src/app/                приложение: FastAPI и его слои
      api/                  роутеры: /chat, /session/*, /health
      dto/                  DTO границы на pydantic (*Dto / *_dto.py)
      services/             сценарии: ChatService
      repositories/         SQLite-история сессий
      create_app.py         сборка приложения, lifespan, зависимости
      dependencies.py       Dependencies и провайдеры для Depends
      kc_agent.py           документ, промпт и имя инструмента КЦ
    tests/                   unit- и API-тесты без сети и вызова LLM (покрытие ≥ 80% — гейт в pyproject)
    Dockerfile              образ приложения
    infra/phoenix, infra/langfuse   контейнеры наблюдаемости (true.yml / false.yml), включаются из корневого compose

## Отладка

- Чанки для чтения глазами: `.artifacts/chunks.md`. Схема графа агента: `.artifacts/agent_graph.md`. В контейнере они лежат внутри образа (backend работает не от root), забрать к себе: `docker compose cp backend:/app/.artifacts ./artifacts`.
- Phoenix: трассы, чанки в retriever-спане, токены. Langfuse: сессии, граф агента, стоимость.
- Приватность: `TRACE_HIDE_INPUTS=true`, `TRACE_HIDE_OUTPUTS=true`. Режим отправки: `TRACE_BATCH`.

## Правила кода

Один файл = один класс. Сверху главный метод в одну строку, детали ниже. Готовые инструменты пакетов вместо своих.

Логика модуля объясняется в `README.md` его папки (блок «Логика»), в коде — только комментарии «почему»: обход бага, странный порядок, неочевидный выбор.
