"""Индексация документа. Читать класс RagIndexer."""

from __future__ import annotations  # отложенные аннотации типов

from pathlib import Path  # путь к документу

from langchain_core.documents import Document  # чанк документа
from langchain_core.vectorstores import InMemoryVectorStore, VectorStore  # векторное хранилище в памяти

from core.config import Settings  # настройки приложения
from core.observability import Tracer  # трассировщик
from core.rag.chunk_dumper import ChunkDumper  # выгрузка чанков в файл
from core.rag.chunk_merger import ChunkMerger  # склейка заголовков с абзацами
from core.rag.document_loader import DocumentLoader  # загрузка и нарезка документа
from core.rag.embeddings_factory import EmbeddingsFactory  # модель эмбеддингов


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class RagIndexer:
    """Документ -> чанки -> эмбеддинги -> векторное хранилище. Каждый этап виден в Phoenix."""

    # ГЛАВНЫЙ МЕТОД: путь к документу -> готовое хранилище.
    def index(self, path: Path) -> VectorStore:
        """Проиндексировать документ."""
        return self._embedded(self._chunked(path))  # чанки -> хранилище

    def __init__(self, settings: Settings, tracer: Tracer) -> None:
        """Запомнить настройки и трассировщик."""
        self._settings = settings  # настройки приложения
        self._tracer = tracer  # трассировщик для спанов

    # ДЕТАЛИ: ниже фасада.
    def _chunked(self, path: Path) -> list[Document]:
        """Загрузить и нарезать документ; чанки пишем в файл и в атрибуты спана."""
        with self._tracer.span("rag.chunking", {"rag.source": str(path)}):  # шаг в трассе
            chunks = ChunkMerger(drop_title=self._settings.rag_drop_title).merge(DocumentLoader().load(path))  # нарезка + склейка
            dump_path = ChunkDumper().dump(chunks)  # файл с чанками для чтения глазами
            self._tracer.annotate(self._chunk_stats(chunks, dump_path))  # статистика в спан
        return chunks  # готовые чанки

    def _chunk_stats(self, chunks: list[Document], dump_path: Path) -> dict[str, int | str]:
        """Число чанков, средняя длина, путь к выгрузке."""
        total_chars = sum(len(chunk.page_content) for chunk in chunks)  # суммарная длина текста
        return {
            "rag.chunks.count": len(chunks),  # сколько чанков
            "rag.chunks.avg_chars": total_chars // max(len(chunks), 1),  # средняя длина чанка
            "rag.chunks.dump": str(dump_path),  # где лежит читаемая выгрузка
        }

    def _embedded(self, chunks: list[Document]) -> VectorStore:
        """Посчитать эмбеддинги чанков и сложить в хранилище."""
        with self._tracer.span("rag.embedding", {"rag.embedding.model": self._settings.embedding_model}):  # шаг в трассе
            return InMemoryVectorStore.from_documents(chunks, EmbeddingsFactory.create(self._settings))  # чанки -> векторы
