"""Агент по документу КЦ. Читать функцию create_kc_agent."""

from pathlib import Path  # путь к документу

from langchain_core.tools import BaseTool  # тип инструмента
from langchain_core.vectorstores import VectorStore  # векторное хранилище

from core import Settings, Tracer  # настройки и трассировщик
from core.agent import GraphDumper, RagAgent, SearchToolFactory  # блоки агента
from core.llm import ChatModelFactory  # сборка чат-модели
from core.rag import RagIndexer  # индексация документа

DOCUMENT = Path(__file__).parent / "data" / "КЦ.docx"  # документ для индексации
TOOL_NAME = "search_document"  # имя инструмента, которое видит модель
TOOL_DESCRIPTION = "Ищет фрагменты в памятке для консультации по документу КЦ. Вызывай для любого вопроса по документу, можно несколько раз с разными запросами."  # когда вызывать
SYSTEM_PROMPT = (  # правила поведения агента
    "Ты вежливый консультант юридической компании по банкротству. Для вопросов по документу сначала вызови search_document, "
    "при нехватке данных вызови ещё раз с другим запросом. Отвечай только по найденному. "
    "Если в найденном ответа нет, так и скажи. На приветствия отвечай без поиска."
    "Отвечай коротко и локанично."
    "Запрещено ссылаться на источники, никогда не говори чтобы берешь информацию из документа, говори от себя!"
)


# ─────────────────────────────────────────────────────────────
# ГЛАВНАЯ ФУНКЦИЯ: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
def create_kc_agent(settings: Settings, tracer: Tracer) -> RagAgent:
    """Документ -> хранилище -> инструмент -> агент."""
    return _agent(settings, _search_tool(settings, _index(settings, tracer)))  # документ -> агент


# ─────────────────────────────────────────────────────────────
# ДЕТАЛИ: ниже фасада.
# ─────────────────────────────────────────────────────────────
def _index(settings: Settings, tracer: Tracer) -> VectorStore:
    """Нарезка и эмбеддинги документа под одним шагом в трассе."""
    with tracer.span("app.startup"):  # шаг в трассе
        return RagIndexer(settings, tracer).index(DOCUMENT)  # документ -> хранилище


def _search_tool(settings: Settings, store: VectorStore) -> BaseTool:
    """Хранилище -> инструмент поиска."""
    return SearchToolFactory.create(store, settings.rag_top_k, TOOL_NAME, TOOL_DESCRIPTION)  # инструмент


def _agent(settings: Settings, tool: BaseTool) -> RagAgent:
    """Модель + инструмент + правила -> агент; схема графа в .artifacts."""
    agent = RagAgent(ChatModelFactory.create(settings), [tool], SYSTEM_PROMPT, settings.session_history_limit)  # агент
    GraphDumper().dump(agent.graph_mermaid())  # схема графа для чтения глазами
    return agent  # готовый агент
