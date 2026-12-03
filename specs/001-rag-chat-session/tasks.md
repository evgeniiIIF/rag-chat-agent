---

description: "Task list for the RAG chat session feature"
---

# Tasks: Чат с RAG-агентом и историей сессии

**Input**: Design documents from `specs/001-rag-chat-session/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`

**Tests**: включены, потому что план (Phase D) требует unit/API/e2e-проверки. Тестовые задачи идут до реализации и должны падать до неё.

**Organization**: задачи сгруппированы по пользовательским историям; каждая история — отдельный проверяемый инкремент.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: можно выполнять параллельно (разные файлы, нет зависимости от незавершённых задач)
- **[Story]**: `[US1]`, `[US2]`, `[US3]` — привязка к истории из `spec.md`
- В описании всегда указан точный путь к файлу

## Path Conventions

- Backend: `llm-lab/src/...`, тесты — `llm-lab/tests/...`
- Frontend: `frontend/src/...`, тесты — `frontend/tests/...`
- Запуск: `compose.yaml`, `.env.example`, `README.md` в корне

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: подготовить общие файлы и тестовые зависимости; кода фичи ещё нет.

- [X] T001 [P] Создать корневой `.gitignore` с `.env`, `llm-lab/.state/`, `frontend/dist/`, `frontend/node_modules/`, `.artifacts/` в `/home/jon/Projects/test-tasks/rag-chat-agent/.gitignore`
- [X] T002 [P] Добавить `.state/` в `/home/jon/Projects/test-tasks/rag-chat-agent/llm-lab/.gitignore`, чтобы SQLite-файл истории не попадал в git
- [X] T003 [P] Добавить dev-зависимости `pytest`, `pytest-asyncio`, `httpx` и `[tool.pytest.ini_options]` (`pythonpath = ["src"]`, `testpaths = ["tests"]`) в `llm-lab/pyproject.toml`, обновить `llm-lab/uv.lock`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: общие настройки, от которых зависят обе P1-истории.

**⚠️ CRITICAL**: без T004 нельзя фиксировать лимиты и TTL в реализациях.

- [X] T004 Добавить в `llm-lab/src/core/config.py` настройки `session_db_path` (`.state/history.sqlite3`), `session_ttl_hours=24`, `session_history_limit=30`, `message_max_chars=2000` с env-алиасами; сверить с `data-model.md: Session.ttl, ChatRequest.question, ChatRequest.session_id`

**Checkpoint**: настройки доступны через `get_settings()`, можно начинать US1.

---

## Phase 3: User Story 1 - Получить ответ агента на вопрос (Priority: P1) 🎯 MVP

**Goal**: пользователь отправляет вопрос и видит ответ агента вместе с шагами; история ещё не сохраняется.

**Independent Test**: открыть приложение, отправить один вопрос, увидеть сообщение пользователя, ответ и блок шагов; второй запрос не уходит до завершения первого.

### Tests for User Story 1

> Написать до реализации, убедиться, что падают.

- [X] T005 [P] [US1] API-тесты `POST /chat` и `GET /health` с фейковым агентом: ответ `answer + steps`, 422 на пустой вопрос, 502 при ошибке агента — `llm-lab/tests/api/test_chat_routes.py`
- [X] T006 [P] [US1] Unit-тесты `ChatService.ask`: возвращает результат агента, не глотает исключение — `llm-lab/tests/unit/test_chat_service.py`
- [X] T007 [P] [US1] Unit-тесты zod-схем `answer + steps` и компонента шагов — `frontend/tests/unit/chatSchema.test.ts`, `frontend/tests/unit/chatSteps.test.tsx`
- [X] T008 [P] [US1] E2E-сценарий: пустой ввод заблокирован, отправка вопроса показывает ответ и шаги (API перехвачен через `page.route`) — `frontend/tests/e2e/chat.spec.ts`

### Implementation for User Story 1

- [X] T009 [P] [US1] Обновить DTO: `ChatRequest` (question после trim 1–2000, session_id 1–64, user_id) и `ChatResponse` (answer, steps) в `llm-lab/src/app/chat_request.py`, `llm-lab/src/app/chat_response.py`; поля — `data-model.md: ChatRequest.question, ChatRequest.session_id, ChatRequest.user_id, ChatResponse.answer, ChatResponse.steps`
- [X] T010 [P] [US1] Создать `ChatService.ask(question)` — оркестрация вызова агента без истории в `llm-lab/src/app/chat_service.py`
- [X] T011 [US1] Подключить `ChatService` и `POST /chat` в `llm-lab/src/app/chat_routes.py`, маппинг ошибок агента в 502 с безопасным `detail`, обновить сборку в `llm-lab/src/app/app_factory.py` (зависит от T009, T010)
- [X] T012 [P] [US1] Свести zod-схемы к `chatRequestSchema` и `chatResponseSchema` с `answer + steps`, удалить `sources/blocks/state/booking/profile` — `frontend/src/features/chat/types.ts`
- [X] T013 [US1] Упростить `postChat` до `{question, session_id}`, убрать лог `state/chunks/llm` — `frontend/src/features/chat/api/chatApi.ts` (зависит от T012)
- [X] T014 [P] [US1] Создать компонент раскрываемого списка шагов `ChatSteps` (`details/summary`, «Шаги (N)») — `frontend/src/components/ChatSteps.tsx`
- [X] T015 [US1] Переписать отправку в `ChatPage`: оптимистичное сообщение, `maxLength=2000`, блокировка при `isPending`, обработка ошибки, доступная кнопка `aria-label="Отправить"` — `frontend/src/pages/ChatPage.tsx` (зависит от T012, T013)
- [X] T016 [US1] Упростить `ChatMessageList`: убрать blocks/known/booking/question, рендерить `answer` и `ChatSteps` под ответом — `frontend/src/components/ChatMessageList.tsx` (зависит от T014)
- [X] T017 [US1] Обновить публичные экспорты и затронутые README: `frontend/src/features/chat/index.ts`, `llm-lab/README.md`, `frontend/README.md` — описать контракт `answer + steps` и отображение шагов

**Checkpoint**: US1 работает самостоятельно: ответ и шаги есть, история не требуется.

---

## Phase 4: User Story 2 - Продолжить диалог в рамках сессии (Priority: P1)

**Goal**: сервер хранит пары «вопрос — ответ — шаги» по `session_id`; история восстанавливается после перезагрузки, «Новый чат» начинает с чистого листа.

**Independent Test**: отправить два вопроса, перезагрузить страницу — оба ответа и их шаги на месте; нажать «Новый чат» — лента пуста, старая сессия пуста.

### Tests for User Story 2

> Написать до реализации, убедиться, что падают.

- [X] T018 [P] [US2] Unit-тесты `SessionStore`: append/history/reset/TTL-очистка/порядок/изоляция сессий на `tmp_path` — `llm-lab/tests/unit/test_session_store.py`
- [X] T019 [P] [US2] Unit-тесты `ConversationBuilder`: история → `HumanMessage`/`AIMessage`, лимит 30 — `llm-lab/tests/unit/test_conversation_builder.py`
- [X] T020 [P] [US2] API-тесты `GET /session/history` и `POST /session/reset`: пустая история, шаги в ответе, идемпотентный reset — `llm-lab/tests/api/test_session_routes.py`
- [X] T021 [P] [US2] Unit-тесты `ChatService` с историей: передаёт последние 30 реплик агенту и сохраняет пару только при успехе — `llm-lab/tests/unit/test_chat_service.py`
- [X] T022 [P] [US2] Frontend-тесты восстановления истории с шагами и сброса сессии — `frontend/tests/unit/chatHistory.test.tsx`
- [X] T023 [P] [US2] E2E-сценарий: reload восстанавливает историю и шаги, «Новый чат» очищает ленту (API перехвачен) — `frontend/tests/e2e/history.spec.ts`

### Implementation for User Story 2

- [X] T024 [P] [US2] Создать доменный `ChatTurn` (`role`, `content`, `steps`) — `llm-lab/src/core/history/chat_turn.py`; поля — `data-model.md: ChatTurn.role, ChatTurn.content, ChatTurn.steps`
- [X] T025 [P] [US2] Создать `SessionStore` на stdlib `sqlite3`: схема `exchanges`, WAL, `append/history/reset/purge_expired`, `TypeAdapter(list[str])` для шагов — `llm-lab/src/core/history/session_store.py`; поля — `data-model.md: Exchange.id, Exchange.session_id, Exchange.question, Exchange.answer, Exchange.steps, Exchange.created_at, Session.session_id, Session.created_at, Session.last_activity, Session.ttl`
- [X] T026 [P] [US2] Создать `ConversationBuilder` (история → сообщения LangChain, обрезка до лимита) — `llm-lab/src/core/agent/conversation_builder.py`
- [X] T027 [US2] Расширить `RagAgent.ask(question, history, callbacks)`, использовать `ConversationBuilder` — `llm-lab/src/core/agent/rag_agent.py` (зависит от T026)
- [X] T028 [US2] Расширить `ChatService`: читать историю из store, передавать агенту, сохранять пару с шагами — `llm-lab/src/app/chat_service.py` (зависит от T025, T027)
- [X] T029 [US2] Создать DTO истории `ChatHistory` и `ResetResponse`, DTO `ChatTurn` для API — `llm-lab/src/app/chat_history.py` (зависит от T024); поля — `data-model.md: ChatHistory.session_id, ChatHistory.messages, ResetResponse.status`
- [X] T030 [US2] Добавить `GET /session/history`, `POST /session/reset`, создать store в `AppFactory` и очищать просроченные сессии при старте — `llm-lab/src/app/chat_routes.py`, `llm-lab/src/app/app_factory.py` (зависит от T025, T028, T029)
- [X] T031 [P] [US2] Добавить zod-схемы `chatTurnSchema`, `chatHistorySchema` и типы шагов истории — `frontend/src/features/chat/types.ts`
- [X] T032 [US2] Добавить `getHistory` и `resetSession` в API-клиент, обновить hooks `useHistory`/сброс — `frontend/src/features/chat/api/chatApi.ts`, `frontend/src/features/chat/stores/useChat.ts` (зависит от T031)
- [X] T033 [US2] Восстанавливать историю с шагами, показывать ошибку загрузки с повтором, очищать сервер и кэш по «Новый чат» — `frontend/src/pages/ChatPage.tsx` (зависит от T031, T032)
- [X] T034 [US2] Обновить README: поток истории, TTL и лимиты, endpoint-ы — `llm-lab/src/core/history/README.md`, `llm-lab/README.md`, `frontend/README.md`

**Checkpoint**: US1 и US2 работают вместе; store/history-тесты проходят независимо от UI.

---

## Phase 5: User Story 3 - Запустить весь проект одной командой (Priority: P2)

**Goal**: `docker compose up --build` из корня поднимает frontend, backend и обязательные зависимости; `/api` проксируется без ручной настройки.

**Independent Test**: на чистой копии заполнить `.env`, выполнить одну команду, открыть `http://localhost:8080`, отправить вопрос и получить ответ.

### Tests for User Story 3

- [X] T035 [US3] Проверить `docker compose config` и smoke-сценарий `curl` к `/health` и frontend `/` после запуска; зафиксировать команды в `specs/001-rag-chat-session/quickstart.md`

### Implementation for User Story 3

- [X] T036 [P] [US3] Создать `frontend/nginx.conf` (SPA fallback, `/api/` → `http://backend:8000/`, `proxy_read_timeout 180s`) и скопировать его в runtime-слой `frontend/Dockerfile`
- [X] T037 [P] [US3] Добавить dev-proxy `/api` → `http://localhost:8000` с очисткой префикса в `frontend/vite.config.ts`
- [X] T038 [US3] Создать корневой `compose.yaml`: `backend` (build `llm-lab`, healthcheck, env_file), `frontend` (build `frontend`, порт 8080, healthcheck, `depends_on` healthy), `include` Phoenix/Langfuse по флагам (зависит от T036)
- [X] T039 [P] [US3] Создать корневой `.env.example` со всеми ключами backend и флагами `PHOENIX_ENABLE`/`LANGFUSE_ENABLE`; убедиться, что backend получает те же переменные через `env_file`
- [X] T040 [P] [US3] Создать корневой `README.md`: одна команда запуска, порты, флаги, поведение истории при `restart` и `down`, ссылки на `quickstart.md`

**Checkpoint**: весь проект поднимается одной командой; чат и история работают через `http://localhost:8080`.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: финальные проверки и чистота после всех историй.

- [X] T041 [P] Прогнать backend-check: `cd llm-lab && uv run ruff check src tests && uv run ruff format --check src tests && uv run pytest`; исправить замечания
- [X] T042 [P] Прогнать frontend-check: `cd frontend && npm run check`; затем `PLAYWRIGHT_BASE_URL=http://localhost:8080 npm run e2e`; исправить замечания
- [X] T043 Пройти `quickstart.md` на чистом запуске: сценарии 1–7, включая `docker compose restart backend` (история сохраняется) и `down` + `up` (история очищается)
- [X] T044 Убрать оставшийся мёртвый код расширенного ответа (`sources/blocks/state/booking/profile`), проверить единый блок «Логика» в README затронутых папок и ссылки в корневом README

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: без зависимостей, T001–T003 параллельно.
- **Foundational (Phase 2)**: после Setup; T004 блокирует все истории.
- **US1 (Phase 3)**: после T004. Тесты T005–T008 — параллельно, затем реализация T009–T017.
- **US2 (Phase 4)**: после US1 (нужны `/chat` и `ChatService`). Домен/store T024–T026 можно начинать сразу после T004; end-to-end — после T030/T033.
- **US3 (Phase 5)**: после US1 для проверки чата; compose можно собирать параллельно с US2, но smoke-тест требует готового frontend.
- **Polish (Phase 6)**: после US1–US3.

### User Story Dependencies

- **US1 (P1)**: независима после Foundational; даёт MVP без истории.
- **US2 (P1)**: зависит от US1 в части `/chat` и `ChatService`; store/domain тестируются отдельно.
- **US3 (P2)**: зависит от US1 для сценария «отправить вопрос»; сам запуск независим.

### Within Each User Story

- Тесты — до реализации и должны падать.
- DTO/модели — до сервисов; сервисы — до маршрутов; маршруты — до UI.
- Каждая история заканчивается своим checkpoint и проверкой.

### Parallel Opportunities

- Setup: T001, T002, T003.
- US1: T005–T008 (тесты); T009, T010, T012, T014 параллельно; T013 после T012; T011 после T009/T010; T015/T016 после T013/T014.
- US2: T018–T023 (тесты); T024–T026 параллельно; T027 после T026; T028 после T025/T027; T029–T031 параллельно; T032 после T031; T033 после T031/T032; T034 после реализации.
- US3: T036, T037, T039, T040 параллельно; T038 после T036.

---

## Parallel Example: User Story 1

```bash
# Тесты
Task: "API-тесты POST /chat — llm-lab/tests/api/test_chat_routes.py"
Task: "Unit-тесты ChatService — llm-lab/tests/unit/test_chat_service.py"
Task: "Unit-тесты схем и ChatSteps — frontend/tests/unit/"
Task: "E2E ответ и шаги — frontend/tests/e2e/chat.spec.ts"

# Независимые файлы реализации
Task: "DTO answer + steps — llm-lab/src/app/chat_request.py, chat_response.py"
Task: "ChatService без истории — llm-lab/src/app/chat_service.py"
Task: "Zod-схемы answer + steps — frontend/src/features/chat/types.ts"
Task: "Компонент ChatSteps — frontend/src/components/ChatSteps.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "SessionStore на SQLite — llm-lab/src/core/history/session_store.py"
Task: "ChatTurn — llm-lab/src/core/history/chat_turn.py"
Task: "ConversationBuilder — llm-lab/src/core/agent/conversation_builder.py"
Task: "Zod-схемы истории — frontend/src/features/chat/types.ts"
```

---

## Implementation Strategy

### MVP First

MVP — **US1 + US2** (обе P1): ответ с шагами и история сессии. US1 отдельно даёт демонстрацию ответа, но без требования сохранять историю.

1. Phase 1 + Phase 2.
2. US1 → проверить независимо (ответ + шаги).
3. US2 → проверить историю и «Новый чат».
4. US3 → единый запуск.
5. Polish → полный check и quickstart.

### Incremental Delivery

1. Foundation → US1: чат отвечает, steps видны.
2. US2: reload сохраняет историю, reset очищает.
3. US3: всё поднимается одной командой.
4. Polish: тесты, README, удаление мёртвого кода.

### Parallel Team Strategy

- После T004: разработчик A — US1 (backend DTO/service/routes), разработчик B — US1 (frontend types/steps/page), разработчик C — US2 domain/store.
- US2 routes/UI и US3 compose подключаются после первых P1-инкрементов.

---

## Notes

- `[P]` — разные файлы и отсутствие зависимости от незавершённых задач.
- Один файл не редактируется двумя параллельными задачами.
- После каждой истории — свой checkpoint и независимая проверка.
- Тесты не ходят в сеть и не вызывают LLM: фейковый агент и временная SQLite.
- README папок обновляются в тех же задачах, где меняется их логика.
