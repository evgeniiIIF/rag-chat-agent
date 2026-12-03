# src/features/chat/stores

Хуки react-query по одному на операцию.

## Логика (шаги)

1. `useChat()` — `useMutation<ChatResponse, Error, ChatRequest>` поверх `postChat`; состояние «идёт запрос» = `isPending`.
2. `useHistory(sessionId)` — `useQuery` с ключом `["history", sessionId]`; смена `sessionId` автоматически даёт новый запрос.
3. `useResetSession()` — мутация `resetSession`; на успехе `removeQueries(["history"])`, чтобы старый кеш не всплыл.

Ошибки: не глотаются — `isError` из хуков поднимается в `useChatPage` (баннеры «Повторить»/TTL).

Почему так: кеш, ретраи и инвалидация — готовый react-query, своего стора нет (правило react.md: никаких `useEffect` для загрузки данных).
