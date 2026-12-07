# backend/tests

Тесты без сети и без вызова LLM: модель, хранилище и документ подменяются фейками.

## Логика

1. Что делает — проверяет узлы `core` в изоляции и HTTP-поведение `app` через `TestClient`.
2. Entry point — `make check` из корня проекта (`uv run pytest -q`).
3. Вход → Выход:
   - вход: исходники `src/`, временные файлы `tmp_path`;
   - выход: exit 0 при покрытии ≥ 80 % (гейт в `pyproject.toml`).
4. Цепочка вызовов:
   1. `unit/` — узлы: `chat_service`, `session_store`, `config`, `chunk_merger`, `conversation_builder`, `rag_indexer`, `rag_agent`, `step_printer`, `dumpers`, `llm_factories`, `tracers`.
   2. `api/` — `TestClient` с `Dependencies` из фейков: коды 200/422/502/503, DTO, история и сброс.
   3. Фейки подставляются в конструкторы сервисов или в `app.state.services`, реальные зависимости не поднимаются.
   4. Живой прогон контейнеров — отдельно, `make smoke`, не здесь.
5. Файлы:
   - `unit/` — быстрые тесты узлов без сети и БД.
   - `api/` — HTTP-тесты маршрутов на фейковых зависимостях.
   - `README.md` — эта карта.

Почему так: пирамида 70/20/10 (`rules/testing.md`) — unit без сети, живой стек только в `make smoke`; порядок тестов не важен, ожиданий по таймеру нет.
