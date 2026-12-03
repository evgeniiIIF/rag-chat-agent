"""Пакет rag: загрузка, нарезка и индексация документа."""

from core.rag.chunk_dumper import ChunkDumper  # выгрузка чанков в файл
from core.rag.chunk_merger import ChunkMerger  # склейка заголовков с абзацами
from core.rag.document_loader import DocumentLoader  # загрузка и нарезка документа
from core.rag.embeddings_factory import EmbeddingsFactory  # модель эмбеддингов
from core.rag.rag_indexer import RagIndexer  # индексация документа

__all__ = ["ChunkDumper", "ChunkMerger", "DocumentLoader", "EmbeddingsFactory", "RagIndexer"]  # публичный интерфейс пакета
