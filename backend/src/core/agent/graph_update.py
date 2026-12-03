"""Форма шага графа LangGraph. Читать класс NodeUpdate."""

from __future__ import annotations  # отложенные аннотации типов

from typing import TypedDict  # описание формы словаря

from langchain_core.messages import BaseMessage  # сообщения узла


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class NodeUpdate(TypedDict, total=False):
    """Что вернул один узел графа: пока только сообщения."""

    messages: list[BaseMessage]  # сообщения узла: вызов инструмента, результат, ответ


GraphUpdate = dict[str, NodeUpdate]  # шаг графа: имя узла -> его поля
