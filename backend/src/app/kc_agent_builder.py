"""Сборка агента по КЦ.docx. Читать класс KcAgentBuilder."""

from pathlib import Path  # путь к документу

from langchain_core.tools import BaseTool  # тип инструмента
from langchain_core.vectorstores import VectorStore  # векторное хранилище

from core import Settings, Tracer  # настройки и трассировщик
from core.agent import GraphDumper, RagAgent, SearchToolFactory  # блоки агента
from core.llm import ChatModelFactory  # сборка чат-модели
from core.rag import RagIndexer  # индексация документа


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class KcAgentBuilder:
    """Всё, что специфично для КЦ: документ, промпт, имя и описание инструмента."""

    DOCUMENT = Path(__file__).parent / "data" / "КЦ.docx"  # документ для индексации
    TOOL_NAME = "search_document"  # имя инструмента, которое видит модель
    TOOL_DESCRIPTION = (
        "Ищет фрагменты в памятке для консультации по документу КЦ. Вызывай для любого вопроса по документу, можно несколько раз с разными запросами."  # когда вызывать
    )
    SYSTEM_PROMPT = (  # правила поведения агента
        "Ты помощник консультанта. Для вопросов по документу сначала вызови search_document, "
        "при нехватке данных вызови ещё раз с другим запросом. Отвечай только по найденному. "
        "Если в найденном ответа нет, так и скажи. На приветствия отвечай без поиска."
    )

    # ГЛАВНЫЙ МЕТОД: документ -> хранилище -> инструмент -> агент.
    def build(self) -> RagAgent:
        """Собрать агента по документу."""
        return self._agent(self._tool(self._indexed()))  # документ -> агент

    def __init__(self, settings: Settings, tracer: Tracer) -> None:
        """Запомнить настройки и трассировщик."""
        self._settings = settings  # настройки приложения
        self._tracer = tracer  # трассировщик для спанов

    # ДЕТАЛИ: ниже фасада.
    def _indexed(self) -> VectorStore:
        """Нарезка и эмбеддинги документа под одним шагом в трассе."""
        with self._tracer.span("app.startup"):  # шаг в трассе
            return RagIndexer(self._settings, self._tracer).index(self.DOCUMENT)  # документ -> хранилище

    def _tool(self, store: VectorStore) -> BaseTool:
        """Хранилище -> инструмент поиска."""
        return SearchToolFactory.create(store, self._settings.rag_top_k, self.TOOL_NAME, self.TOOL_DESCRIPTION)  # инструмент

    def _agent(self, tool: BaseTool) -> RagAgent:
        """Модель + инструмент + правила -> агент; схема графа в .artifacts."""
        agent = RagAgent(
            ChatModelFactory.create(self._settings),
            [tool],
            self.SYSTEM_PROMPT,
            self._settings.session_history_limit,
        )  # агент
        GraphDumper().dump(agent.graph_mermaid())  # схема графа для чтения глазами
        return agent  # готовый агент
