# Implementation Plan: Чат с RAG-агентом и историей сессии

**Branch**: `001-rag-chat-session` | **Date**: 2026-12-02 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-rag-chat-session/spec.md`

## Summary

Собрать существующие backend (FastAPI + LangGraph) и frontend (React + Vite) в один продукт: пользователь отправляет вопрос, получает `answer` и `steps`, история пар «вопрос — ответ» вместе с шагами хранится на сервере по `session_id` и восстанавливается после перезагрузки страницы. Весь проект поднимается одной командой `docker compose up` из корня репозитория: nginx раздаёт собранный frontend и проксирует `/api` в backend, поэтому отдельная настройка адресов и CORS не нужна.

## Technical Context

**Language/Version**: Python 3.10 (backend, как в `pyproject.toml`), TypeScript 5.5 / React 18.3 (frontend)

**Primary Dependencies**: FastAPI, LangGraph/LangChain, pydantic v2, uvicorn; React, Vite, zod, TanStack Query, Tailwind; nginx (runtime frontend). Новых runtime-зависимостей нет

**Storage**: SQLite через stdlib `sqlite3`; файл внутри контейнера backend (без volume), поэтому история переживает перезагрузку страницы и перезапуск контейнера, но очищается при полной остановке и повторном создании проекта

**Testing**: backend — pytest + FastAPI TestClient (httpx), unit + API-тесты с фейковым агентом; frontend — vitest + Testing Library, zod-схемы; e2e — Playwright. Команды: `cd backend && uv run pytest`, `cd frontend && npm run check`, `cd frontend && npm run e2e`

**Target Platform**: Linux-контейнеры (Docker Compose), браузер (desktop, мобильный layout уже есть)

**Project Type**: Web application (monorepo: `backend/` backend + `frontend/`)

**Performance Goals**: 95% ответов и шагов в интерфейсе ≤30 с; восстановление истории ≤1 с при 50 сообщениях; интерфейс реагирует на отправку мгновенно (оптимистичное сообщение)

**Constraints**: история для агента — последние 30 сообщений; длина вопроса 1–2000 символов; TTL сессии 24 ч; один экземпляр backend (SQLite); полный запуск ≤5 мин после сборки образов; индексация документа при старте 20–120 с

**Scale/Scope**: демонстрационный/тестовый проект, анонимные пользователи, 1 backend-реплика, до 50 сообщений в одной сессии, без авторизации и без горизонтального масштабирования

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` содержит только шаблонные заглушки (`[PRINCIPLE_1_NAME]`, `[GOVERNANCE_RULES]`) и не ратифицирован, поэтому формальных gate-требований нет.

Применяются правила проекта из `/home/jon/.pi/agent/rules/` и `AGENTS.md`:

- ✅ Слои: router (interface) → `ChatService` (application) → `ChatTurn` (domain) → `SessionStore` (infrastructure); зависимости через конструктор.
- ✅ Один файл — одна роль/класс; stepdown и метрики соблюдаются.
- ✅ Границы (HTTP, env, БД) — pydantic-схемы; без `Any`/голых `dict`.
- ✅ Готовые решения: stdlib `sqlite3`, FastAPI `TestClient`, npm-пакеты; своего велосипеда нет.
- ✅ README затронутых папок обновляются в тех же шагах.
- ✅ Тесты на новые узлы (store, builder, service, routes, схемы, UI-шаги).

## Project Structure

### Documentation (this feature)

```text
specs/001-rag-chat-session/
├── plan.md              # этот файл
├── research.md          # Phase 0: решения и альтернативы
├── data-model.md        # Phase 1: сущности, поля, правила, переходы
├── quickstart.md        # Phase 1: проверка end-to-end
├── contracts/
│   ├── chat-api.md      # HTTP-контракт backend
│   └── ui-contract.md   # поведение интерфейса и состояния
├── checklists/
│   └── requirements.md  # чек-лист качества спецификации
└── tasks.md             # Phase 2 (/speckit.tasks, не создаётся здесь)
```

### Source Code (repository root)

```text
compose.yaml                     # единый запуск: frontend + backend + опциональная инфраструктура
.env.example                     # единые настройки для compose (backend-ключи + флаги)
README.md                        # корень: запуск одной командой, верхний поток

frontend/
├── Dockerfile                   # multi-stage: build -> nginx
├── nginx.conf                   # SPA fallback + proxy /api -> backend:8000
├── vite.config.ts               # dev-proxy /api -> localhost:8000
├── src/
│   ├── components/
│   │   ├── ChatMessageList.tsx  # пузыри сообщений
│   │   ├── ChatSteps.tsx        # новый: список шагов ответа
│   │   └── messageFormat.tsx
│   ├── features/chat/
│   │   ├── types.ts             # zod: answer + steps, history
│   │   ├── api/chatApi.ts       # postChat, getHistory, resetSession
│   │   ├── stores/useChat.ts    # react-query hooks
│   │   ├── session.ts           # session_id в localStorage
│   │   └── index.ts
│   └── pages/ChatPage.tsx       # восстановление истории, отправка, ошибки
└── tests/
    ├── unit/                    # схемы, session, ChatSteps
    └── e2e/                     # отправка, ответ+шаги, восстановление

backend/
├── src/
│   ├── core/
│   │   ├── history/             # новый пакет
│   │   │   ├── chat_turn.py     # доменный DTO одного сообщения
│   │   │   ├── session_store.py # SQLite: append/history/reset/purge
│   │   │   └── __init__.py
│   │   ├── agent/
│   │   │   ├── conversation_builder.py  # новый: история -> messages
│   │   │   ├── rag_agent.py             # ask(question, history, callbacks)
│   │   │   └── ...
│   │   └── config.py            # TTL, лимиты
│   └── app/
│       ├── chat_service.py      # новый: оркестрация agent + store
│       ├── chat_request.py      # валидация вопроса и session_id
│       ├── chat_response.py     # answer + steps
│       ├── chat_history.py      # новый: DTO истории
│       ├── chat_routes.py       # /chat, /session/history, /session/reset, /health
│       └── app_factory.py       # сборка store + service
├── tests/
│   ├── unit/                    # store, conversation builder, chat service
│   └── api/                     # routes с фейковым агентом
└── README.md
```

**Structure Decision**: Используется существующая структура monorepo. Backend сохраняет деление `core/` (переносимые блоки: история, агент) и `app/` (FastAPI, маршруты, сборка). Frontend сохраняет feature-модуль `features/chat` и прикладные компоненты. Единая точка входа — `compose.yaml` в корне, потому что требование «один `docker compose up`» относится ко всему проекту, а не к отдельной папке.

## Implementation Phases

### Phase A — Backend: история и контракт

1. Добавить настройки `SESSION_TTL_HOURS`, `SESSION_HISTORY_LIMIT`, `MESSAGE_MAX_CHARS` с дефолтами 24 / 30 / 2000.
2. Добавить `ChatTurn` (роль, текст, шаги) и `SessionStore` на stdlib `sqlite3`:
   - таблица `exchanges` (id, session_id, question, answer, steps JSON, created_at);
   - `append`, `history`, `reset`, `purge_expired`;
   - WAL, транзакция, ленивая очистка по TTL.
3. Добавить `ConversationBuilder`: история → `HumanMessage`/`AIMessage`, лимит 30; `RagAgent.ask(question, history)` использует его.
4. Добавить `ChatService`: взять историю, спросить агента, сохранить пару с шагами.
5. Расширить HTTP-контракт: `POST /chat`, `GET /session/history`, `POST /session/reset`; `ChatRequest` — вопрос 1–2000 и `session_id` 1–64; ошибки агента → 502 с безопасным текстом.
6. Собрать store и service в `AppFactory`, добавить тесты с фейковым агентом.
7. Обновить `backend/README.md` и `src/core/history/README.md`: поток "роут → сервис → store", TTL, лимиты, почему SQLite.

### Phase B — Frontend: ответ, шаги, история

1. Свести zod-схемы к контракту `answer + steps`; история — `{messages: [{role, content, steps}]}`.
2. `chatApi`: `postChat` (question + session_id), `getHistory`, `resetSession`; убрать лог состояния.
3. `ChatPage`: восстановление истории с шагами; отправка без клиентской истории; ошибка истории с повтором; лимит 2000; «Новый чат» очищает сервер и кэш.
4. `ChatSteps`: раскрываемый список шагов у каждого ответа, в том числе восстановленного.
5. Доступная кнопка отправки (`button`, `aria-label="Отправить"`), состояние загрузки, защита от двойной отправки.
6. Обновить `frontend/README.md`: контракт "ответ + шаги", восстановление истории, команды проверки.

### Phase C — Единый запуск

1. `frontend/nginx.conf`: SPA fallback и `location /api/` → `http://backend:8000/` с таймаутом 180 с.
2. `frontend/Dockerfile`: копировать nginx-конфиг; `frontend/vite.config.ts`: dev-proxy.
3. Корневой `compose.yaml`: `backend` (build `backend`, healthcheck), `frontend` (build `frontend`, порт 8080, depends_on healthy), `include` для Phoenix/Langfuse по флагам.
4. Корневой `.env.example` и README: `cp .env.example .env`, заполнить ключи, `docker compose up --build`.
5. Обновить корневой `README.md`: единственная точка входа, порты, флаги, поведение истории при `restart` и `down`.

### Phase D — Проверка

1. Backend: unit-тесты store/builder/service, API-тесты маршрутов, `ruff` + `pytest`.
2. Frontend: обновить unit-тесты схем и компонентов, `npm run check`; e2e — отправка, шаги, восстановление.
3. Пройти `quickstart.md` на чистом запуске, включая перезапуск контейнера и полную остановку.

## Complexity Tracking

Нарушений нет: новых сервисов, БД и runtime-зависимостей не добавляется; SQLite выбран как минимальное хранилище под требование «переживает перезапуск части, но не полную остановку».
