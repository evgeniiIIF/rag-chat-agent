"""История -> сообщения LangChain. Читать класс ConversationBuilder."""

from __future__ import annotations  # отложенные аннотации типов

from collections.abc import Sequence  # любой список реплик

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage  # типы сообщений графа

from core.history import ChatTurn  # доменная реплика


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ConversationBuilder:
    """Превращает реплики в контекст агента и держит лимит."""

    def __init__(self, limit: int = 30) -> None:
        """Запомнить, сколько последних реплик отдавать агенту."""
        self._limit = limit

    def build(self, history: Sequence[ChatTurn]) -> list[AnyMessage]:
        """Последние реплики -> HumanMessage/AIMessage по порядку."""
        recent = list(history)[-self._limit :]  # обрезаем старые реплики
        return [self._message(turn) for turn in recent]  # роль -> тип сообщения

    # ДЕТАЛИ: ниже фасада.
    def _message(self, turn: ChatTurn) -> AnyMessage:
        """Одна реплика -> одно сообщение LangChain."""
        if turn.role == "user":
            return HumanMessage(content=turn.content)
        return AIMessage(content=turn.content)
