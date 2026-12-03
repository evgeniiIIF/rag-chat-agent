"""Настройки приложения. Читать функцию get_settings; структура конфига — класс Settings."""

from __future__ import annotations  # отложенные аннотации типов

from functools import lru_cache  # кеш: настройки читаем один раз

from pydantic import Field, SecretStr  # поле с алиасом и скрытый секрет
from pydantic_settings import BaseSettings, SettingsConfigDict  # база настроек из env и .env


# ─────────────────────────────────────────────────────────────
# ГЛАВНАЯ ФУНКЦИЯ: единственный вход к настройкам.
# ─────────────────────────────────────────────────────────────
@lru_cache  # один экземпляр на процесс
def get_settings() -> Settings:
    """Синглтон настроек: читаем .env один раз за процесс."""
    return Settings()  # читаем env и .env


# ─────────────────────────────────────────────────────────────
# СТРУКТУРА КОНФИГА: секции идут сверху вниз по важности.
# ─────────────────────────────────────────────────────────────
class Settings(BaseSettings):
    """Все настройки. Свои можно передать явно: Settings(openai_model=...)."""

    model_config = SettingsConfigDict(  # как читать настройки
        env_file=".env",  # .env из папки запуска, то есть из проекта, куда встроен модуль
        env_file_encoding="utf-8",  # кодировка файла
        extra="ignore",  # лишние переменные (например COMPOSE_PROFILES) игнорируем
    )

    # --- LLM: провайдер (OpenAI-совместимый) ---
    openai_api_key: SecretStr = Field(default=SecretStr(""), alias="OPENAI_API_KEY")  # ключ провайдера (скрыт в логах)
    openai_base_url: str = Field(default="https://api.openai.com/v1", alias="OPENAI_BASE_URL")  # адрес провайдера
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")  # имя модели

    # --- LLM: параметры вызова (None = не передавать, решает провайдер) ---
    llm_temperature: float | None = Field(default=None, alias="LLM_TEMPERATURE")  # температура
    llm_timeout_seconds: float = Field(default=60.0, alias="LLM_TIMEOUT_SECONDS")  # таймаут запроса
    llm_max_retries: int = Field(default=2, alias="LLM_MAX_RETRIES")  # повторы при ошибках

    # --- RAG ---
    embedding_model: str = Field(default="text-embedding-3-small", alias="EMBEDDING_MODEL")  # модель эмбеддингов (у polza.ai с префиксом openai/)
    rag_top_k: int = Field(default=4, alias="RAG_TOP_K")  # сколько чанков отдавать модели
    rag_drop_title: bool = Field(default=True, alias="RAG_DROP_TITLE")  # выкидывать чанк-заголовок документа

    # --- История сессии ---
    session_db_path: str = Field(default=".state/history.sqlite3", alias="SESSION_DB_PATH")  # файл SQLite с историей
    session_ttl_hours: int = Field(default=24, ge=1, alias="SESSION_TTL_HOURS")  # сколько часов живёт сессия
    session_history_limit: int = Field(default=30, ge=1, alias="SESSION_HISTORY_LIMIT")  # сообщений истории для агента (15 пар)
    message_max_chars: int = Field(default=2000, ge=1, alias="MESSAGE_MAX_CHARS")  # максимум символов в вопросе

    # --- Наблюдаемость: что включено (те же флаги читает docker compose) ---
    tracing_enabled: bool = Field(default=True, alias="TRACING_ENABLED")  # главный выключатель трассировки
    phoenix_enable: bool = Field(default=True, alias="PHOENIX_ENABLE")  # слать трассы в Phoenix
    langfuse_enable: bool = Field(default=False, alias="LANGFUSE_ENABLE")  # слать трассы в Langfuse
    trace_batch: bool = Field(default=False, alias="TRACE_BATCH")  # False: слать сразу (отладка), True: пачками (прод)
    trace_hide_inputs: bool = Field(default=False, alias="TRACE_HIDE_INPUTS")  # скрыть входы в трассах (приватность)
    trace_hide_outputs: bool = Field(default=False, alias="TRACE_HIDE_OUTPUTS")  # скрыть выходы в трассах (приватность)

    # --- Наблюдаемость: Phoenix ---
    phoenix_collector_endpoint: str = Field(default="http://localhost:6006/v1/traces", alias="PHOENIX_COLLECTOR_ENDPOINT")  # куда слать трассы
    phoenix_project_name: str = Field(default="rag-chat-agent", alias="PHOENIX_PROJECT_NAME")  # проект в Phoenix

    # --- Наблюдаемость: Langfuse ---
    langfuse_public_key: str = Field(default="", alias="LANGFUSE_PUBLIC_KEY")  # публичный ключ проекта
    langfuse_secret_key: SecretStr = Field(default=SecretStr(""), alias="LANGFUSE_SECRET_KEY")  # секретный ключ проекта
    langfuse_base_url: str = Field(default="http://localhost:3000", alias="LANGFUSE_BASE_URL")  # адрес Langfuse

    # --- Приложение ---
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")  # уровень логов
