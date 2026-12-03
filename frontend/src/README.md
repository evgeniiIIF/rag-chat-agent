# frontend/src

Слои фронтенда (канон — `rules/react.md`): `app` → `pages` → `components` / `features` → `shared`.

## Логика (шаги)

1. `app/main.tsx` — `QueryClientProvider` + `ChatPage`, высота shell по `visualViewport`.
2. `pages/ChatPage.tsx` — только сборка блоков, состояние берёт из `useChatPage`.
3. `features/chat/` — единственное место, где живут запросы к API, zod-схемы и логика ленты.
4. `shared/api/` — `HttpClient` + interceptors; `shared/ui/` — атомы.
5. `components/` — презентационные блоки без fetch.

Направление импортов только вниз: `pages` → `features`/`components` → `shared`. Алиас `@/` = `src/` (запрет `../../` — eslint).

## Папки

- `app/` — composition root и env.
- `pages/` — `ChatPage`.
- `components/` — шапка, алерты, лента, шаги, композер.
- `features/chat/` — типы, api, react-query хуки, `useChatPage`.
- `shared/api/`, `shared/ui/` — переиспользуемое.
- `styles/index.css` — тёмная палитра и BEM-каркас.
