# app/repositories

Слой данных: SQLite-реализация порта `core.history.SessionRepository`.

## Логика

1. Что делает — хранит пары «вопрос — ответ — шаги» по сессиям в файле SQLite и лениво удаляет истёкшие.
2. Entry point — `session_store.py:SessionStore`.
3. Вход → Выход:
   - вход: `session_id`, вопрос, ответ, шаги; путь к файлу и TTL из `Settings` (`SESSION_DB_PATH`, `SESSION_TTL_HOURS`);
   - выход: `list[ChatTurn]` по порядку записи либо `StoreUnavailableError`;
   - когда читается конфиг: на старте приложения в `create_app._start`, путь по умолчанию `.state/history.sqlite3`.
4. Цепочка вызовов:
   1. `SessionStore.__init__` — создаёт папку и схему `exchanges` с индексами по `(session_id, id)` и `created_at`.
   2. `history(session_id)` — сначала удаляет пары старше TTL, затем отдаёт реплики сессии.
   3. `append(...)` — проверяет пару через `ChatTurn`, пишет вопрос, ответ и шаги одной транзакцией.
   4. `reset(session_id)` — удаляет все пары сессии; повторный сброс не ошибка.
   5. `purge_expired()` — стартовая уборка сессий, истёкших пока сервис лежал.
   6. `ping()` — `SELECT 1` для `/health/readiness`; ошибка файла превращается в `StoreUnavailableError`.
5. Файлы:
   - `session_store.py` — `SessionStore`: схема, WAL, `busy_timeout`, TTL, чтение и запись пар.
   - `__init__.py` — публичный интерфейс пакета.

Почему так: доступ к БД живёт только здесь (`rules/fastapi.md`: SQL в repository, не в service); SQLite вместо отдельного сервиса — `docker compose restart` историю сохраняет, `down` + `up` очищает.
