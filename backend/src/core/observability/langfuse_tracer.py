"""Трассировка в Langfuse. Читать класс LangfuseTracer."""

from __future__ import annotations  # отложенные аннотации типов

import logging  # предупреждения о недоступности Langfuse
import os  # переменные окружения для клиента Langfuse
from collections.abc import Mapping  # тип атрибутов спана
from contextlib import AbstractContextManager  # тип контекста
from typing import Any  # тип значений атрибутов

from langchain_core.callbacks import BaseCallbackHandler  # тип callback-обработчика LangChain
from langfuse import Langfuse, get_client, propagate_attributes  # клиент Langfuse и метки трассы
from langfuse.langchain import CallbackHandler  # нативная интеграция LangChain и LangGraph

from core.config import Settings  # настройки приложения
from core.observability.trace_context import TraceContext  # метки трассы
from core.observability.tracer import Tracer  # интерфейс трассировщика

logger = logging.getLogger(__name__)  # логгер модуля


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class LangfuseTracer(Tracer):
    """Отправляет трассы в Langfuse: граф агента строится из callbacks, свои шаги и метки идут тем же клиентом."""

    # ГЛАВНЫЙ МЕТОД: настроить клиент Langfuse -> проверить связь.
    def enable(self) -> None:
        """Подключить Langfuse."""
        self._warn_if_unreachable(self._configure_client())  # клиент -> проверка ключей и адреса

    def __init__(self, settings: Settings) -> None:
        """Запомнить настройки; клиент создаётся в enable()."""
        self._settings = settings  # настройки приложения

    def context(self, trace_marks: TraceContext) -> AbstractContextManager[Any]:
        """Сессия, пользователь, теги и метаданные для всех шагов внутри блока with."""
        return propagate_attributes(
            user_id=trace_marks.user_id or None, session_id=trace_marks.session_id or None, tags=trace_marks.tags, metadata=self._metadata(trace_marks)
        )  # метки трассы

    def span(self, name: str, attributes: Mapping[str, Any] | None = None) -> AbstractContextManager[Any]:
        """Свой шаг: родитель для шагов агента внутри блока with."""
        return get_client().start_as_current_observation(as_type="span", name=name, metadata=dict(attributes or {}))  # новый шаг

    def annotate(self, attributes: Mapping[str, Any]) -> None:
        """Дописать метаданные в текущий шаг."""
        get_client().update_current_span(metadata=dict(attributes))  # метаданные в активный шаг

    def callbacks(self) -> list[BaseCallbackHandler]:
        """Handler для агента: по нему Langfuse строит граф LangGraph."""
        return [CallbackHandler()]  # новый handler на каждый вызов

    def flush(self) -> None:
        """Дослать неотправленные данные."""
        get_client().flush()  # отправить всё накопленное

    # ДЕТАЛИ: ниже фасада.
    def _configure_client(self) -> Langfuse:
        """Ключи и адрес из настроек -> окружение -> клиент Langfuse."""
        for name, value in self._env().items():  # по переменным окружения
            os.environ[name] = value  # клиент Langfuse читает настройки из окружения
        return get_client()  # общий клиент процесса

    def _env(self) -> dict[str, str]:
        """Переменные окружения для клиента Langfuse."""
        env = {
            "LANGFUSE_PUBLIC_KEY": self._settings.langfuse_public_key,  # публичный ключ
            "LANGFUSE_SECRET_KEY": self._settings.langfuse_secret_key.get_secret_value(),  # секретный ключ
            "LANGFUSE_BASE_URL": self._settings.langfuse_base_url,  # адрес Langfuse
            "LANGFUSE_HOST": self._settings.langfuse_base_url,  # то же для старых версий SDK
        }
        if not self._settings.trace_batch:  # режим отладки: хотим видеть шаги сразу
            env.update({"LANGFUSE_FLUSH_AT": "1", "LANGFUSE_FLUSH_INTERVAL": "1"})  # слать без накопления
        return env  # готовый набор

    def _warn_if_unreachable(self, client: Langfuse) -> None:
        """Предупредить, если Langfuse недоступен или ключи неверны."""
        try:  # проверка идёт по сети
            ok = client.auth_check()  # ключи и адрес верны?
        except Exception as error:  # сеть недоступна
            logger.warning("Langfuse недоступен: %s", error)  # причина
            return  # дальше без проверки
        if not ok:  # ключи отвергнуты
            logger.warning("Langfuse отверг ключи: проверь LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY и LANGFUSE_BASE_URL")  # что проверить

    def _metadata(self, trace_marks: TraceContext) -> dict[str, str] | None:
        """Метаданные только строками; версия промпта идёт сюда же."""
        raw = {**(trace_marks.metadata or {}), "prompt_template_version": trace_marks.prompt_template_version}  # всё в одном словаре
        flat = {key: str(value) for key, value in raw.items() if value not in ("", None)}  # без пустых, значения строками
        return flat or None  # пусто -> не передавать
