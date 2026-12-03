# frontend/tests

Unit в jsdom и e2e в браузере; сеть в обоих случаях замокана.

## Логика (шаги)

1. `unit/` — `vitest` + `@testing-library/react`: zod-схемы (`chatSchema`), сессия (`session`), шаги ответа (`chatSteps`), история и «Новый чат» (`chatHistory`).
2. `e2e/` — Playwright: `chat.spec.ts` (пустой ввод заблокирован, ответ со шагами) и `history.spec.ts` (reload восстанавливает историю, «Новый чат» сбрасывает сессию); сеть замокана через `page.route`.
3. Запуск — `npm run unit` / `npm run e2e`, из корня — `make check`.

Почему так: dev-сервер для e2e поднимает сам Playwright (`webServer`), состояние хранится в localStorage — тесты чистят его в `beforeEach`, чтобы порядок не влиял (правило testing.md).
