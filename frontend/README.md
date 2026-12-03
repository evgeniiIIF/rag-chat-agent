# Frontend · RAG Chat

React 18 + Vite 7 + TypeScript strict + zod 4 + react-query + Tailwind CSS + Vitest 5.

## Логика (шаги)

1. `app/main.tsx` — `QueryClientProvider` + `ChatPage`, высота shell по `visualViewport`; `app/env.ts` разбирает `VITE_*` через zod.
2. `pages/ChatPage` — только раскладка; состояние берёт из `features/chat/useChatPage`.
3. `features/chat` — `session` (id в localStorage), `stores` (react-query), `api` (`httpClient.send(schema)`), `useChatPage` (лента, отправка, история, «Новый чат»).
4. `shared/api` — `HttpClient` + `csrf`/`unauthorized` interceptors; `shared/ui` — атомы `UIButton`/`UIInput`.
5. `components` — презентационные блоки без fetch.

## Команды

- `npm install` — зависимости
- `npm run dev` — dev-сервер (Vite, hot-reload)
- `npm run build` — production-сборка
- `npm run check` — eslint + tsc --noEmit + vitest
- `npm run e2e` — Playwright; сервер поднимает сам (`webServer`), браузеры ставятся один раз: `npx playwright install chromium-headless-shell`
- `tests/unit/*.test.ts(x)` — zod-схемы и компоненты в jsdom
- `tests/e2e/` — критические сценарии в браузере (сеть замокана через `page.route`)

## Слои (rules/react.md)

- `app/` — composition root, env
- `shared/api/` — HttpClient + interceptors (CSRF, Unauthorized); `send(schema)` разбирает ответ через zod 4
- `shared/ui/` — UI-атомы (UIButton, UIInput)
- `components/` — презентационные блоки: `ChatHeader`, `ChatAlerts`, `ChatMessageList`, `ChatSteps`, `ChatComposer`
- `features/chat/` — типы (zod), api, `useChat`/`useHistory`/`useResetSession` (react-query), `useChatPage` (состояние ленты)
- `pages/` — `ChatPage`: только сборка блоков, ~50 строк

## UI

- **Тёмная тема** — единственная: палитра задана в `styles/index.css`.
- **ChatGPT-style**: пузыри сообщений, аватарки, индикатор «печатает…».
- **Шаги агента** свёрнуты в «Шаги (N)» под ответом и раскрываются по клику.
- **История сессии** восстанавливается с сервера после reload вместе с шагами; ошибка загрузки показывает баннер с «Повторить».
- **«Новый чат»** создаёт новый `session_id`, очищает ленту и сбрасывает старую сессию на сервере.
- **Tailwind CSS** + inline-стили для инпута (гарантия контраста).

## Env

См. `.env.example`. Vite пробрасывает только переменные с префиксом `VITE_`.

## Docker и прокси

- `Dockerfile` — multi-stage: `npm run build` → nginx со статикой.
- `nginx.conf` — SPA fallback и `location /api/` → `http://backend:8000/` (префикс срезается, таймаут 180 с). Слушает IPv4 и IPv6; healthcheck compose ходит на `127.0.0.1`.
- В dev то же делает Vite proxy `/api` → `http://localhost:8000` с очисткой префикса.
- Единый запуск из корня: `docker compose up --build`, интерфейс на `http://localhost:8080`.
