from langchain_core.documents import Document

from core.rag.chunk_merger import ChunkMerger


def doc(text: str) -> Document:
    """Чанк с одним и тем же источником."""
    return Document(page_content=text, metadata={"source": "КЦ.docx"})


def texts(chunks: list[Document]) -> list[str]:
    return [chunk.page_content for chunk in chunks]


def test_merge_glues_heading_to_next_chunk() -> None:
    chunks = [doc("4. Оплата"), doc("Абонент платит раз в месяц.")]

    assert texts(ChunkMerger().merge(chunks)) == ["4. Оплата\nАбонент платит раз в месяц."]


def test_merge_glues_several_headings_in_order() -> None:
    chunks = [doc("Глава 4"), doc("4.1 Оплата"), doc("Абонент платит.")]

    assert texts(ChunkMerger().merge(chunks)) == ["Глава 4\n4.1 Оплата\nАбонент платит."]


def test_merge_keeps_sentence_as_content_not_heading() -> None:
    chunks = [doc("Абонент платит раз в месяц."), doc("Второй абзац.")]

    assert texts(ChunkMerger().merge(chunks)) == ["Абонент платит раз в месяц.", "Второй абзац."]


def test_merge_keeps_multiline_chunk_as_content() -> None:
    chunks = [doc("Список:\n- один\n- два")]

    assert texts(ChunkMerger().merge(chunks)) == ["Список:\n- один\n- два"]


def test_merge_keeps_long_chunk_as_content() -> None:
    long_text = "а" * 150

    assert texts(ChunkMerger().merge([doc(long_text)])) == [long_text]


def test_merge_drops_document_title_when_asked() -> None:
    chunks = [doc("Договор оказания услуг"), doc("Абонент платит.")]

    assert texts(ChunkMerger(drop_title=True).merge(chunks)) == ["Абонент платит."]


def test_merge_keeps_title_when_flag_is_off() -> None:
    chunks = [doc("Договор оказания услуг"), doc("Абонент платит.")]

    assert texts(ChunkMerger().merge(chunks)) == ["Договор оказания услуг\nАбонент платит."]


def test_merge_keeps_title_when_first_chunk_is_not_heading() -> None:
    chunks = [doc("Абонент платит."), doc("Второй абзац.")]

    assert texts(ChunkMerger(drop_title=True).merge(chunks)) == ["Абонент платит.", "Второй абзац."]


def test_merge_keeps_trailing_headings_as_separate_chunk() -> None:
    chunks = [doc("Абонент платит."), doc("Приложение 1"), doc("Приложение 2")]

    assert texts(ChunkMerger().merge(chunks)) == ["Абонент платит.", "Приложение 1\nПриложение 2"]


def test_merge_returns_empty_list_for_empty_input() -> None:
    assert ChunkMerger().merge([]) == []
