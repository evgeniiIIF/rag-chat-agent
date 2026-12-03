# src/app

Composition root: env и точка входа.

## Логика (граф)

```text
`main.tsx`
 ├─ `env` (см. ниже) → `document.title`
 ├─ высота: `visualViewport.height` → CSS `--app-height` (иначе `100dvh`), пересчёт на resize/scroll/orientationchange
 └─ `createRoot(#root).render(<QueryClientProvider><ChatPage/></QueryClientProvider>)`

`env.ts`
 ├─ `z.object({ VITE_API_BASE_URL: min(1).default("/api"), VITE_APP_NAME: min(1).default("RAG Chat") })`
 └─ `parse(import.meta.env)` — падение на старте, если ключи неверны
```

Почему так: env читается только здесь (правило react.md), форма проверяется zod — parse, don't validate; `#root` отсутствует → явная ошибка, а не белый экран.
