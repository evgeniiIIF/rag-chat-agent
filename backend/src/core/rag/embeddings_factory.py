"""Создание модели эмбеддингов. Читать класс EmbeddingsFactory."""

from __future__ import annotations  # отложенные аннотации типов

from langchain_core.embeddings import Embeddings  # общий тип эмбеддингов LangChain
from langchain_openai import OpenAIEmbeddings  # эмбеддинги через OpenAI-совместимый API

from core.config import Settings  # настройки приложения


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class EmbeddingsFactory:
    """Собирает модель эмбеддингов из настроек."""

    # ГЛАВНЫЙ МЕТОД: настройки -> модель эмбеддингов.
    @staticmethod
    def create(settings: Settings) -> Embeddings:
        """Эмбеддинги у того же провайдера, что и чат-модель."""
        return OpenAIEmbeddings(  # модель с параметрами настроек
            model=settings.embedding_model,  # имя модели эмбеддингов
            api_key=settings.openai_api_key,  # ключ провайдера
            base_url=settings.openai_base_url,  # адрес провайдера
            timeout=settings.llm_timeout_seconds,  # таймаут запроса
            max_retries=settings.llm_max_retries,  # повторы при ошибках
            check_embedding_ctx_length=False,  # не считать токены tiktoken: провайдер не только OpenAI
        )
