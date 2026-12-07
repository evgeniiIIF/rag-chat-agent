"""Агент на LangGraph. Читать класс RagAgent."""

from __future__ import annotations  # отложенные аннотации типов

import logging  # причина падения идёт в лог, а не в ответ API
from collections.abc import Iterator  # тип потока шагов
from typing import Any, cast  # Any — форма состояния графа у библиотеки; cast — из перегруженного stream

from langchain.agents import create_agent  # готовый граф агента: модель <-> инструменты
from langchain_core.callbacks import BaseCallbackHandler  # тип callback-обработчика
from langchain_core.language_models import BaseChatModel  # тип чат-модели
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage  # сообщения модели и пользователя
from langchain_core.tools import BaseTool  # тип инструмента

from core.agent.agent_failed_error import AgentFailedError  # единая ошибка агента
from core.agent.agent_result import AgentResult  # результат работы агента
from core.agent.conversation_builder import ConversationBuilder  # история -> сообщения
from core.agent.graph_update import GraphUpdate  # форма шага графа
from core.agent.step_printer import StepPrinter  # читаемый вывод шагов
from core.history import ChatTurn  # реплика истории

logger = logging.getLogger(__name__)  # лог падений модели и инструментов


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class RagAgent:
    """Агент: сам решает, искать ли в документе, сколько раз и когда отвечать."""

    # ГЛАВНЫЙ МЕТОД: вопрос -> итоговый ответ и все шаги.
    def ask(
        self,
        question: str,
        history: list[ChatTurn] | None = None,
        callbacks: list[BaseCallbackHandler] | None = None,
    ) -> AgentResult:
        """Прогнать вопрос с историей через агента до конца."""
        try:  # ошибки библиотеки переводим в доменную один раз, здесь же логируем причину
            return self._collect(self.stream(question, history, callbacks))  # шаги -> ответ и журнал
        except AgentFailedError:  # уже наш тип: не оборачиваем второй раз
            raise
        except Exception as error:  # у модели и инструментов нет общего базового класса ошибок
            logger.exception("агент не смог ответить")
            raise AgentFailedError(type(error).__name__) from error

    def __init__(
        self,
        chat_model: BaseChatModel,
        tools: list[BaseTool],
        system_prompt: str,
        history_limit: int = 30,
    ) -> None:
        """Собрать граф агента из модели, инструментов и правил поведения."""
        self._graph = create_agent(chat_model, tools, system_prompt=system_prompt)  # готовый граф LangGraph
        self._conversation = ConversationBuilder(history_limit)  # история в контекст агента
        self._printer = StepPrinter()  # вывод шагов: один на все вопросы

    def stream(
        self,
        question: str,
        history: list[ChatTurn] | None = None,
        callbacks: list[BaseCallbackHandler] | None = None,
    ) -> Iterator[GraphUpdate]:
        """Шаги агента по одному: решение модели, вызов инструмента, результат, ответ."""
        messages: list[AnyMessage | dict[str, Any]] = [
            *self._conversation.build(history or []),
            HumanMessage(content=question),
        ]  # история + новый вопрос; форма — как у create_agent
        updates = self._graph.stream({"messages": messages}, config={"callbacks": callbacks or []}, stream_mode="updates")  # шаги графа + callbacks трассировки
        return cast(Iterator[GraphUpdate], updates)  # cast: у stream несколько режимов, нам нужен updates

    def graph_mermaid(self) -> str:
        """Схема графа в формате mermaid."""
        return self._graph.get_graph().draw_mermaid()  # текст схемы

    # ДЕТАЛИ: ниже фасада.
    def _collect(self, updates: Iterator[GraphUpdate]) -> AgentResult:
        """Пройти все шаги: копим журнал и запоминаем последний ответ модели."""
        steps: list[str] = []  # читаемый журнал шагов
        answer = ""  # итоговый ответ
        for update in updates:  # по шагам графа
            steps.append(self._printer.render(update))  # описание шага
            answer = self._answer_of(update) or answer  # обновляем ответ, если он в этом шаге
        return AgentResult(answer=answer, steps=steps)  # итог

    def _answer_of(self, update: GraphUpdate) -> str:
        """Текст ответа модели без вызовов инструментов, если он есть в шаге."""
        messages = [message for payload in update.values() for message in payload.get("messages", [])]  # все сообщения шага
        texts = [str(message.content) for message in messages if isinstance(message, AIMessage) and not message.tool_calls]  # ответы без вызовов инструментов
        return texts[-1] if texts else ""  # последний ответ или пусто
