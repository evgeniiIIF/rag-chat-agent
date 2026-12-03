# Quickstart: Чат с RAG-агентом и историей сессии

**Feature**: `001-rag-chat-session` | **Date**: 2026-12-02

## Предварительные требования

- Docker Engine + Docker Compose v2.24+ (нужен `include` и подстановка переменных в путь).
- Ключ OpenAI-совместимого провайдера для LLM и эмбеддингов.
- Свободные порты: `8080` (интерфейс), `8000` (API, отладочно), при включении — `6006` (Phoenix), `3000` (Langfuse).

## Настройка (один раз)

```bash
cp .env.example .env
# заполнить OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL, EMBEDDING_MODEL
```

`PHOENIX_ENABLE` и `LANGFUSE_ENABLE` по умолчанию `false`: для проверки чата наблюдаемость не нужна. Backend получает те же переменные через `env_file`.

## Запуск (одна команда)

```bash
docker compose config > /dev/null   # проверить подстановку .env и include
docker compose up --build
```

Первый запуск собирает образы и индексирует документ при старте backend (20–120 с). Готовность:

```bash
docker compose ps                 # backend и frontend — healthy
curl -fsS http://localhost:8000/health   # {"status":"ok"}
curl -fsS http://localhost:8080/ | head  # HTML интерфейса
```

Открыть:

- интерфейс чата — <http://localhost:8080>
- API-документация — <http://localhost:8000/docs>
- Phoenix — <http://localhost:6006> (если `PHOENIX_ENABLE=true`)
- Langfuse — <http://localhost:3000> (если `LANGFUSE_ENABLE=true`; admin@local.dev / admin12345)

Остановка:

```bash
docker compose down
```

## Проверочные сценарии

### 1. Ответ и шаги

1. Открыть <http://localhost:8080>.
2. Ввести «Какая минимальная сумма долга?» и нажать «Отправить».
3. Ожидаемо: сообщение пользователя появляется сразу, затем ответ агента и раскрываемый блок «Шаги (N)» с шагами в порядке выполнения.
4. Ожидаемо: пока ответ не пришёл, кнопка заблокирована и виден индикатор «печатает…».

Проверка API напрямую:

```bash
curl -s -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"Какая минимальная сумма долга?","session_id":"manual-1"}'
# {"answer":"...","steps":["...", "..."]}
```

### 2. Восстановление истории после перезагрузки

1. Отправить два вопроса в одной сессии.
2. Перезагрузить страницу (F5).
3. Ожидаемо: все вопросы и ответы на месте в том же порядке; у каждого ответа снова видны шаги.

```bash
curl -s "http://localhost:8000/session/history?session_id=manual-1"
# {"session_id":"manual-1","messages":[{"role":"user",...},{"role":"assistant","content":"...","steps":["..."]}]}
```

### 3. Новый чат

1. Нажать «Новый чат».
2. Ожидаемо: лента пуста, создан новый `session_id`, старые сообщения не возвращаются.
3. Проверить старую сессию через `/session/history` — пусто.

```bash
curl -s -X POST "http://localhost:8000/session/reset?session_id=manual-1"
# {"status":"ok"}
curl -s "http://localhost:8000/session/history?session_id=manual-1"
# {"session_id":"manual-1","messages":[]}
```

### 4. Изоляция сессий

1. Открыть второе окно в приватном режиме (другой `localStorage`).
2. Отправить вопрос там.
3. Ожидаемо: вторая сессия не видит историю первой; `/session/history` по чужому id возвращает только свои сообщения или пусто.

### 5. Перезапуск отдельной части

```bash
docker compose restart backend
```

После перезапуска обновить страницу: история сохраняется (файл SQLite внутри контейнера).

### 6. Полная остановка

```bash
docker compose down
docker compose up --build
```

Ожидаемо по уточнению B: история прошлых сессий очищена, интерфейс открывается с пустой лентой без ошибок.

### 7. Ошибка обработки

1. Остановить backend: `docker compose stop backend`.
2. Отправить вопрос.
3. Ожидаемо: понятное сообщение об ошибке, вопрос остаётся в ленте, приложение не падает.
4. Поднять backend: `docker compose start backend`, повторить отправку — ответ приходит, дубля в истории нет.

## Автоматические проверки

```bash
# backend
cd backend
uv run ruff check src tests
uv run pytest

# frontend
cd frontend
npm run check

# e2e против запущенного compose
PLAYWRIGHT_BASE_URL=http://localhost:8080 npm run e2e
```

Ожидаемо: все команды завершаются с кодом 0; unit-тесты не ходят в сеть и не вызывают LLM.

## Диагностика

| Симптом | Причина / действие |
|---------|--------------------|
| `docker compose up` падает на `include` | обновить Docker Compose до v2.24+ |
| Интерфейс открылся, но `/api/chat` → 502 | backend ещё индексирует документ; проверить `docker compose ps` и логи `docker compose logs backend` |
| `422` на `/chat` | пустой/длинный вопрос или отсутствует `session_id` |
| `502` на `/chat` | ключ/адрес LLM неверны или провайдер недоступен; смотреть логи backend |
| История пуста после `up --build` | контейнер backend пересоздан — по уточнению B это ожидаемо |
| Порт занят | изменить публикацию портов в `docker-compose.yml` (frontend 8080, backend 8000) |
