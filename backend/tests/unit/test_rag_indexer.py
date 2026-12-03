from collections.abc import Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager, nullcontext
from pathlib import Path
from typing import Any

import pytest
from docling_core.transforms.chunker.hierarchical_chunker import HierarchicalChunker
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import VectorStore
from langchain_docling.loader import ExportType

from core.config import Settings
from core.observability import Tracer
from core.rag.document_loader import DocumentLoader
from core.rag.rag_indexer import RagIndexer

CHUNKS = [Document(page_content="Абонент платит раз в месяц.", metadata={"source": "КЦ.docx"}), Document(page_content="Долг за год.", metadata={"source": "КЦ.docx"})]


class FakeEmbeddings(Embeddings):
    """Эмбеддинги без сети: длина текста как признак."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[float(len(text)), 1.0] for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return [float(len(text)), 1.0]


class RecordingTracer(Tracer):
    """Трассировщик-заглушка: запоминает шаги и атрибуты."""

    def __init__(self) -> None:
        self.spans: list[str] = []
        self.attributes: list[Mapping[str, Any]] = []

    def enable(self) -> None:
        return None  # трассировка не нужна: тест проверяет только шаги и атрибуты

    def span(self, name: str, attributes: Mapping[str, Any] | None = None) -> AbstractContextManager[Any]:
        self.spans.append(name)
        return nullcontext()

    def annotate(self, attributes: Mapping[str, Any]) -> None:
        self.attributes.append(attributes)


class FakeLoader:
    """Загрузчик без docling: отдаёт заранее заданные чанки."""

    def __init__(self, chunks: list[Document]) -> None:
        self.chunks = chunks

    def load(self, path: Path | None = None) -> list[Document]:
        return self.chunks  # путь помнит вызывающий код, загрузчику он не нужен


class FakeDumper:
    """Выгрузка без файла: запоминает последние чанки."""

    def __init__(self, target: Path) -> None:
        self.target = target

    def dump(self, chunks: list[Document]) -> Path:
        self.dumped = chunks
        return self.target


@contextmanager
def patched_indexer(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, chunks: list[Document]) -> Iterator[tuple[RagIndexer, RecordingTracer, FakeDumper]]:
    """Подменить docling и эмбеддинги заглушками: индексация без сети и без моделей."""
    dumper = FakeDumper(tmp_path / "chunks.md")
    monkeypatch.setattr("core.rag.rag_indexer.DocumentLoader", lambda: FakeLoader(chunks))
    monkeypatch.setattr("core.rag.rag_indexer.EmbeddingsFactory.create", lambda settings: FakeEmbeddings())
    monkeypatch.setattr("core.rag.rag_indexer.ChunkDumper", lambda: dumper)
    tracer = RecordingTracer()
    yield RagIndexer(Settings(), tracer), tracer, dumper


def test_index_returns_searchable_store(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    with patched_indexer(monkeypatch, tmp_path, CHUNKS) as (indexer, _, _):
        store = indexer.index(tmp_path / "КЦ.docx")

    assert isinstance(store, VectorStore)
    found = sorted(document.page_content for document in store.similarity_search("запрос", k=2))
    assert found == sorted(chunk.page_content for chunk in CHUNKS)  # порядок задаёт сходство, набор — наши чанки


def test_index_traces_chunking_and_embedding(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    with patched_indexer(monkeypatch, tmp_path, CHUNKS) as (indexer, tracer, _):
        indexer.index(tmp_path / "КЦ.docx")

    assert tracer.spans == ["rag.chunking", "rag.embedding"]


def test_index_reports_chunk_stats(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    with patched_indexer(monkeypatch, tmp_path, CHUNKS) as (indexer, tracer, dumper):
        indexer.index(tmp_path / "КЦ.docx")

    assert tracer.attributes == [
        {
            "rag.chunks.count": 2,
            "rag.chunks.avg_chars": (len(CHUNKS[0].page_content) + len(CHUNKS[1].page_content)) // 2,
            "rag.chunks.dump": str(dumper.target),
        }
    ]
    assert dumper.dumped == CHUNKS


def test_document_loader_delegates_to_docling(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    built: list[Path] = []

    def build(self: DocumentLoader, path: Path) -> FakeLoader:
        built.append(path)  # запомнили, с каким файлом собрали загрузчик
        return FakeLoader(CHUNKS)

    monkeypatch.setattr(DocumentLoader, "_build_loader", build)

    assert DocumentLoader().load(tmp_path / "КЦ.docx") == CHUNKS
    assert built == [tmp_path / "КЦ.docx"]


def test_document_loader_builds_docx_chunk_loader() -> None:
    built = DocumentLoader()._build_loader(Path("КЦ.docx"))

    assert str(built._file_paths[0]) == "КЦ.docx"
    assert built._export_type == ExportType.DOC_CHUNKS
    assert isinstance(built._chunker, HierarchicalChunker)
