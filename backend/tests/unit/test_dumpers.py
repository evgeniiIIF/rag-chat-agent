from pathlib import Path

from langchain_core.documents import Document

from core.agent.graph_dumper import GraphDumper
from core.rag.chunk_dumper import ChunkDumper


def test_dump_writes_every_chunk_with_length(tmp_path: Path) -> None:
    target = tmp_path / ".artifacts" / "chunks.md"

    written = ChunkDumper(target).dump([Document(page_content="раз"), Document(page_content="два раза")])

    assert written == target
    text = target.read_text(encoding="utf-8")
    assert text.startswith("# Чанки (2)")
    assert "## Чанк 1 · 3 симв.\n\nраз" in text
    assert "## Чанк 2 · 8 симв.\n\nдва раза" in text


def test_dump_overwrites_previous_file(tmp_path: Path) -> None:
    target = tmp_path / "chunks.md"
    target.write_text("старое", encoding="utf-8")

    ChunkDumper(target).dump([Document(page_content="новое")])

    assert "старое" not in target.read_text(encoding="utf-8")


def test_dump_writes_empty_file_for_no_chunks(tmp_path: Path) -> None:
    target = tmp_path / "chunks.md"

    ChunkDumper(target).dump([])

    assert target.read_text(encoding="utf-8") == "# Чанки (0)\n\n\n"


def test_graph_dump_wraps_mermaid_into_markdown(tmp_path: Path) -> None:
    target = tmp_path / "graph" / "agent_graph.md"

    written = GraphDumper(target).dump("graph TD; model --> tools")

    assert written == target
    assert target.read_text(encoding="utf-8") == "# Граф агента\n\n```mermaid\ngraph TD; model --> tools\n```\n"
