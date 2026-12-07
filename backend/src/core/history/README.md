# core/history · реплика и порт истории

Домен истории: одна реплика диалога и порт, через который сценарий читает и пишет историю. SQLite-реализация лежит в `app/repositories`.

## Логика

1. Что делает — описывает реплику `ChatTurn` с её инвариантами и порт `SessionRepository` для хранилища истории.
2. Entry point — `chat_turn.py:ChatTurn`, `session_repository.py:SessionRepository`.
3. Вход → Выход:
   - вход: `session_id`, вопрос, ответ, шаги;
   - выход: `list[ChatTurn]` либо `StoreUnavailableError`, если файл истории недоступен.
4. Цепочка вызовов:
   1. `ChatService.ask` — `SessionRepository.history(session_id)` отдаёт историю сессии.
   2. `ChatTurn.__post_init__` — проверяет роль и непустой текст: битая реплика в хранилище не попадает.
   3. `ConversationBuilder.build` — берёт последние N реплик и превращает их в сообщения агента (лимит живёт в агенте).
   4. `ChatService.ask` после успеха — `SessionRepository.append(...)`.
   5. `POST /session/reset` — `SessionRepository.reset(...)`; повторный сброс не ошибка.
5. Файлы:
   - `chat_turn.py` — `ChatTurn`: роль, текст, шаги, проверки домена.
   - `session_repository.py` — `SessionRepository` (Protocol) и `StoreUnavailableError`.
   - `__init__.py` — публичный интерфейс пакета.

Почему так: порт в переносимом `core`, реализация — в `app/repositories`; ядро не зависит от способа хранения (`rules/python.md`: Protocol для портов, DIP в `rules/architecture.md`).
