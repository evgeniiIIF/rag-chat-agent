# src/shared/api

HTTP-слой: один клиент, интерсепторы, разбор ответа схемой.

## Логика (граф)

```text
`httpClient.send(schema, req)` — главный вход
 ├─ `applyInterceptors(req)` — по порядку: `csrfInterceptor` → `unauthorizedInterceptor`
 ├─ `fetch(base + path)`, `credentials: "include"`, `Content-Type: application/json`
 ├─ `!response.ok` → `HttpError(status, bodyText)` (первые 200 символов)
 └─ `schema.parse(await response.json())` → типизированный результат
```

`csrfInterceptor` — для не-GET читает cookie `XSRF-TOKEN` и ставит `X-CSRF-Token`; `unauthorizedInterceptor` — точка расширения 401 → refresh → retry один раз (в MVP без auth — no-op, контракт из `rules/react.md`).

Токены в localStorage не хранятся: только HttpOnly cookie + `credentials: "include"`.

Почему так: сеть и разбор ответа в одном месте — фичи не знают про fetch; `send<T>(schema)` типизирует результат схемой, поэтому `any` на границе нет.

## Файлы

- `httpClient.ts` — `HttpClient`, `HttpError`, типы `HttpRequest`/`Interceptor`.
- `csrfInterceptor.ts`, `unauthorizedInterceptor.ts` — интерсепторы.
- `index.ts` — composition root: `httpClient` с базой из `env`.
