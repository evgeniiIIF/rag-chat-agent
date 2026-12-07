# app/dto

Граница API: DTO на pydantic v2. FastAPI здесь не импортируется, файл = имя класса.

## Логика

1. Что делает — описывает форму запросов и ответов и проверяет вход по схеме до вызова сценария.
2. Entry point — `chat_request_dto.py:ChatRequestDto`, `chat_history_dto.py:ChatHistoryDto`, `health_response_dto.py:HealthResponseDto`.
3. Вход → Выход:
   - вход: неизвестный JSON/query от клиента;
   - выход: провалидированные DTO либо 422 от FastAPI;
   - конфигурация: `.env` не читается вообще; `QUESTION_MAX_CHARS = 2000` — константа протокола, её же держит фронт (`frontend/src/features/chat/types.ts`).
4. Цепочка вызовов:
   1. `session_id_dto.py` — `SessionIdDto` (1..64, маска `[A-Za-z0-9_-]`) и константы маски; тип общий для тела `/chat` и query истории.
   2. `chat_request_dto.py` — `ChatRequestDto`: `QuestionDto` (trim, 1..2000) и `UserIdDto` (≤128); невалидный вход отсекается до сценария, fail-fast.
   3. `chat_response_dto.py` — `ChatResponseDto`: `answer` + `steps`.
   4. `history_message_dto.py` и `chat_history_dto.py` — реплика и ответ истории; `role` ограничен `Literal`.
   5. `reset_response_dto.py` и `health_response_dto.py` — `status` ограничены `Literal`, healthcheck не получит произвольную строку.
5. Файлы:
   - `chat_request_dto.py` — `ChatRequestDto`, `QuestionDto`, `UserIdDto`, лимиты вопроса и пользователя.
   - `chat_response_dto.py` — `ChatResponseDto`.
   - `history_message_dto.py` — `HistoryMessageDto`.
   - `chat_history_dto.py` — `ChatHistoryDto`.
   - `reset_response_dto.py` — `ResetResponseDto`.
   - `health_response_dto.py` — `HealthResponseDto`.
   - `session_id_dto.py` — `SessionIdDto`, `SESSION_ID_PATTERN`, `SESSION_ID_MAX_LENGTH`.
   - `__init__.py` — назначение слоя.

Почему так: роль видна в самом имени (`*Dto`) и в имени файла (`*_dto.py`), поэтому по поиску сразу ясно, что объект граничный, а не доменный (`rules/architecture.md`, «Имя файла = имя класса»). Parse-don't-validate (`rules/types.md`): форма задаётся схемой, ручных проверок `isinstance` и `len()` нет. Лимит вопроса — часть контракта API, поэтому живёт рядом со схемой, а не в конфиге.
