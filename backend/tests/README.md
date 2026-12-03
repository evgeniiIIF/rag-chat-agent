# backend/tests

Тесты без сети и без вызова LLM: модель, хранилище и документ подменяются фейками.

## Логика (шаги)

1. `unit/` — узлы: `chunk_merger`, `conversation_builder`, `rag_indexer`, `rag_agent`, `step_printer`, `dumpers`, `llm_factories`, `chat_service`, `session_store`, `tracers`, `config`.
2. `api/` — `TestClient` + фейковый `ChatService`: коды ответа, DTO, 422/502/503, 404-история.
3. Запуск — только через `make check` из корня (`uv run pytest -q`, покрытие ≥ 80 % — гейт в `pyproject.toml`).

Почему так: unit быстрые и без сети (правило testing.md — 70/20/10), живой прогон контейнеров отдельно — `make smoke`.
