"""Сборка чат-модели из настроек. Читать класс ChatModelFactory."""

from __future__ import annotations  # отложенные аннотации типов

from langchain_core.language_models import BaseChatModel  # общий тип чат-модели
from langchain_openai import ChatOpenAI  # OpenAI-совместимая модель

from core.config import Settings  # настройки приложения


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ChatModelFactory:
    """Собирает чат-модель из настроек .env."""

    # ГЛАВНЫЙ МЕТОД: собрать модель.
    @staticmethod  # метод без экземпляра класса
    def create(settings: Settings) -> BaseChatModel:
        """Вернуть модель OpenAI-совместимого провайдера из .env."""
        return ChatOpenAI(  # модель с параметрами настроек
            model=settings.openai_model,  # имя модели
            api_key=settings.openai_api_key,  # ключ провайдера
            base_url=settings.openai_base_url,  # адрес провайдера
            temperature=settings.llm_temperature,  # None = решает провайдер
            timeout=settings.llm_timeout_seconds,  # таймаут запроса
            max_retries=settings.llm_max_retries,  # повторы при ошибках
        )
