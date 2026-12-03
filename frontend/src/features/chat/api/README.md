# src/features/chat/api

Три вызова backend через `shared/api` — без прямого `fetch`.

## Логика (шаги)

1. `postChat(payload)` → `POST /chat`, разбор `chatResponseSchema` → `ChatResponse`.
2. `getHistory(sessionId)` → `GET /session/history?session_id=...` (`encodeURIComponent`), разбор `chatHistorySchema`.
3. `resetSession(sessionId)` → `POST /session/reset?session_id=...`, разбор `resetResponseSchema`.

Сеть, заголовки и ошибки — в `HttpClient`; здесь только путь, метод и схема ответа.

Почему так: `send(schema)` возвращает уже разобранный тип (parse, don't validate) — приведений `as` и `any` в фиче нет.
