# src/features/chat

Вертикальный срез чата: контракт, запросы и состояние ленты.

## Логика (граф)

```text
`useChatPage()` — модель страницы
 ├─ `sessionId` — из localStorage один раз при монтировании (`session`)
 ├─ `useHistory(sessionId)` → `GET /session/history`
 │   └─ история пришла и сессия новая → `fromHistory` заполняет ленту один раз (`seededFor`), живую переписку не затирает
 ├─ `send()` → `useChat().mutateAsync` → `POST /chat`
 │   ├─ успех → сообщение с `response` (текст + шаги)
 │   └─ ошибка → сообщение «Не удалось получить ответ...»
 ├─ `clearChat()` → новый `session_id` + `POST /session/reset` для старой сессии
 └─ эффекты: автоскролл вниз, возврат фокуса в поле ввода
```

`types.ts` — zod-схемы = источник типов (`ChatResponse`, `ChatRequest`, `ChatHistory`, `ResetResponse`); лимит вопроса `QUESTION_MAX_CHARS = 2000` совпадает с константой backend `app/dto/chat_request_dto.py:QUESTION_MAX_CHARS`.

Ошибки: разбор ответа через `schema.parse` — битый JSON падает сразу, а не превращается в `any`; сброс сессии идемпотентен, его ошибка только показывает баннер.

Почему так: состояние сервера — react-query (кеш, ретраи, инвалидация), локальная лента — `useState`; прямого `fetch` в компонентах нет (правило react.md).

## Файлы

- `types.ts` — схемы и типы контракта, `ChatMessage` для ленты.
- `session.ts` — `getSessionId` / `resetSessionId`, фолбэк в память вкладки, если localStorage недоступен.
- `useChatPage.ts` — `useChatPage`: состояние, эффекты, действия страницы.
- `index.ts` — публичный API фичи.
- `api/` — HTTP-вызовы, `stores/` — хуки react-query.
