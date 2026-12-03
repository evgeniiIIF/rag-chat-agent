# core/history · история сессии

Почему так: история нужна агенту как контекст и пользователю после перезагрузки. Отдельный сервис для этого избыточен, поэтому пары лежат в SQLite-файле внутри backend-контейнера: reload и `docker compose restart` историю сохраняют, `down` + `up` — очищают.

## Логика

`ChatService.ask` → `SessionStore.history` → `ConversationBuilder.build` → агент → `SessionStore.append`

1. `history(session_id)` сначала удаляет пары старше TTL (24 ч), затем отдаёт все реплики сессии по порядку `id`.
2. `ConversationBuilder` берёт последние 30 сообщений (15 пар; лимит живёт в агенте, не в хранилище) и превращает `user`/`assistant` в `HumanMessage`/`AIMessage`.
3. После успешного ответа `append` пишет вопрос, ответ и шаги одной транзакцией; при ошибке агента записи нет.
4. `reset(session_id)` удаляет все пары сессии; повторный сброс не ошибка.
5. `ping()` — `SELECT 1` для `/health/readiness`; недоступность файла превращается в `StoreUnavailableError` (роут отвечает 503).

## Файлы

- `chat_turn.py` — `ChatTurn`: роль, текст, шаги; проверяет непустой текст.
- `session_store.py` — `SessionStore`: схема `exchanges`, WAL, `busy_timeout`, индексы по `(session_id, id)` и `created_at`; `StoreUnavailableError` — ошибка недоступного файла.

## Ограничения

- `session_id`: 1–64 символа `[A-Za-z0-9_-]`, генерирует клиент.
- Вопрос: 1–2000 символов после trim.
- TTL: 24 ч; лимит контекста: 30 сообщений (15 пар).
