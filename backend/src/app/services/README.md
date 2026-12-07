# app/services

Слой логики: сценарии приложения. Про HTTP и SQL не знает.

## Логика

1. Что делает — собирает историю сессии, спрашивает агента и сохраняет пару «вопрос — ответ» только при успехе.
2. Entry point — `chat_service.py:ChatService.ask()`.
3. Вход → Выход:
   - вход: вопрос, `session_id`, callbacks трассировки;
   - выход: `AgentResult` либо `AgentFailedError` от агента;
   - зависимости (`RagAgent`, `SessionRepository`) приходят через конструктор.
4. Цепочка вызовов:
   1. `ChatService.__init__` — запоминает агента и порт хранилища; лимит контекста живёт в агенте.
   2. `ask()` — `SessionRepository.history(session_id)` отдаёт всю историю сессии.
   3. `ask()` — `RagAgent.ask(question, history, callbacks)`; ошибка агента не глушится, летит наверх.
   4. `ask()` — `SessionRepository.append(...)` одной транзакцией только после успешного ответа.
5. Файлы:
   - `chat_service.py` — `ChatService.ask`: история → агент → сохранение.
   - `__init__.py` — публичный интерфейс пакета.

Почему так: единственное место с бизнес-правилом «упавший агент не пишет историю» (`rules/architecture.md`: логика без HTTP и SQL, зависимости через конструктор).
