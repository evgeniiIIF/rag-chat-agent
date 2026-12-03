"""Инструмент поиска по документу для агента. Читать класс SearchToolFactory."""

from __future__ import annotations  # отложенные аннотации типов

from langchain_core.tools import BaseTool, create_retriever_tool  # готовый инструмент из retriever
from langchain_core.vectorstores import VectorStore  # векторное хранилище


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class SearchToolFactory:
    """Превращает хранилище чанков в инструмент, который агент вызывает сам."""

    # ГЛАВНЫЙ МЕТОД: хранилище + имя + описание -> инструмент поиска.
    @staticmethod
    def create(store: VectorStore, top_k: int, name: str, description: str) -> BaseTool:
        """Инструмент поиска top_k чанков по запросу; имя и описание задаёт приложение."""
        return create_retriever_tool(store.as_retriever(search_kwargs={"k": top_k}), name, description)  # retriever -> инструмент
