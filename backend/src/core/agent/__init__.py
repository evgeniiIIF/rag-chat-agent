"""Пакет agent: агент на LangGraph с поиском по документу."""

from core.agent.agent_failed_error import AgentFailedError  # доменная ошибка агента
from core.agent.agent_result import AgentResult  # результат работы агента
from core.agent.conversation_builder import ConversationBuilder  # история -> сообщения
from core.agent.graph_dumper import GraphDumper  # выгрузка схемы графа
from core.agent.rag_agent import RagAgent  # сам агент
from core.agent.search_tool_factory import SearchToolFactory  # инструмент поиска
from core.agent.step_printer import StepPrinter  # читаемый вывод шагов

__all__ = ["AgentFailedError", "AgentResult", "ConversationBuilder", "GraphDumper", "RagAgent", "SearchToolFactory", "StepPrinter"]  # публичный интерфейс пакета
