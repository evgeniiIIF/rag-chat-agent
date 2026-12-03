# core/llm

Сборка чат-модели из настроек.

## Логика (шаги)

1. `ChatModelFactory.create(settings)` — статический метод, состояние не нужно.
2. `ChatOpenAI` с параметрами из `.env`: `OPENAI_MODEL`, `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `LLM_TEMPERATURE`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`.
3. `temperature=None` — не передаём: провайдер решает сам.

Почему так: любой OpenAI-совместимый провайдер (в т.ч. polza.ai) подключается адресом, без своего клиента — готовый пакет `langchain_openai`, своего HTTP-кода нет.
