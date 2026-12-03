"""Читаемый вывод шагов агента. Читать класс StepPrinter."""

from __future__ import annotations  # отложенные аннотации типов

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage  # типы сообщений
from langchain_core.messages.tool import ToolCall  # форма вызова инструмента

from core.agent.graph_update import GraphUpdate  # форма шага графа


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class StepPrinter:
    """Превращает обновление графа в понятные строки: кто, что решил, что получил."""

    MAX_CHARS = 300  # сколько символов длинного текста показывать

    # ГЛАВНЫЙ МЕТОД: обновление графа -> текст для консоли.
    def render(self, update: GraphUpdate) -> str:
        """Все сообщения шага, по строке на сообщение."""
        return "\n".join(self._lines(update))  # строки через перенос

    # ДЕТАЛИ: ниже фасада.
    def _lines(self, update: GraphUpdate) -> list[str]:
        """Строка на каждое сообщение каждого узла."""
        return [f"[{node}] {self._describe(message)}" for node, payload in update.items() for message in payload.get("messages", [])]  # узел + описание

    def _describe(self, message: BaseMessage) -> str:
        """Что это за сообщение: результат поиска, вызов инструмента или ответ."""
        if isinstance(message, ToolMessage):  # результат работы инструмента
            text = str(message.content)  # найденный текст
            return f"результат поиска ({len(text)} симв.): {self._short(text)}"  # длина и начало
        if isinstance(message, AIMessage) and message.tool_calls:  # модель решила вызвать инструмент
            calls = "; ".join(self._call_text(call) for call in message.tool_calls)  # все вызовы
            return f"решил вызвать: {calls}"  # какие инструменты и с чем
        return f"ответ: {self._short(str(message.content))}"  # обычный ответ модели

    def _call_text(self, call: ToolCall) -> str:
        """Вызов инструмента: имя(аргументы)."""
        name = call["name"]  # имя инструмента
        args = call["args"]  # аргументы вызова
        return f"{name}({args})"  # одной строкой

    def _short(self, text: str) -> str:
        """Текст в одну строку, обрезанный до MAX_CHARS."""
        flat = text.replace("\n", " ")  # без переносов
        return flat if len(flat) <= self.MAX_CHARS else flat[: self.MAX_CHARS] + "…"  # обрезка с многоточием
