"""Загрузка документа и нарезка на чанки. Читать класс DocumentLoader."""

from __future__ import annotations  # отложенные аннотации типов

from pathlib import Path  # путь к файлу

from docling_core.transforms.chunker.hierarchical_chunker import HierarchicalChunker  # чанкер по структуре документа (модуль-владелец: в docling.chunking он только реэкспорт)
from langchain_core.documents import Document  # чанк: текст + метаданные
from langchain_docling import DoclingLoader  # загрузчик документов Docling
from langchain_docling.loader import ExportType  # режим экспорта: чанки


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class DocumentLoader:
    """Читает DOCX и режет по структуре: абзац = чанк, список = один чанк."""

    # ГЛАВНЫЙ МЕТОД: файл -> чанки.
    def load(self, path: Path) -> list[Document]:
        """Загрузить документ и вернуть чанки по его структуре."""
        return self._build_loader(path).load()  # собрать загрузчик и прочитать чанки

    # ДЕТАЛИ: ниже фасада.
    def _build_loader(self, path: Path) -> DoclingLoader:
        """Готовый загрузчик Docling с иерархическим чанкером."""
        return DoclingLoader(file_path=str(path), export_type=ExportType.DOC_CHUNKS, chunker=HierarchicalChunker())  # режем по структуре
