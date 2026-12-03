"""Склейка заголовков-подводок со следующим чанком. Читать класс ChunkMerger."""

from __future__ import annotations  # отложенные аннотации типов

from langchain_core.documents import Document  # чанк: текст + метаданные


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ChunkMerger:
    """Приклеивает короткие заголовки и подводки (Список:) к следующему чанку."""

    MAX_HEADING_LENGTH = 100  # текст короче этого может быть заголовком
    SENTENCE_END = (".", "!", "?", ";")  # заголовок не заканчивается этими знаками

    # ГЛАВНЫЙ МЕТОД: убрать заголовок документа -> приклеить заголовки к содержимому.
    def merge(self, chunks: list[Document]) -> list[Document]:
        """Чанки на входе -> чанки с приклеенными заголовками на выходе."""
        return self._glue_headings(self._without_title(chunks))  # два шага в одну строку

    def __init__(self, drop_title: bool = False) -> None:
        """drop_title: выбросить заголовок документа (первый чанк, если он заголовок)."""
        self._drop_title = drop_title  # запоминаем флаг

    # ДЕТАЛИ: ниже фасада.
    def _without_title(self, chunks: list[Document]) -> list[Document]:
        """Отрезать заголовок документа, если так настроено."""
        if self._drop_title and chunks and self._is_heading(chunks[0]):  # первый чанк — заголовок документа?
            return chunks[1:]  # отдаём всё, кроме него
        return chunks  # иначе отдаём как есть

    def _glue_headings(self, chunks: list[Document]) -> list[Document]:
        """Накопить заголовки и приклеить их к ближайшему чанку с содержимым."""
        merged: list[Document] = []  # готовые чанки
        pending: list[str] = []  # заголовки, ждущие своего содержимого
        for chunk in chunks:  # идём по чанкам по порядку
            if self._is_heading(chunk):  # это заголовок?
                pending.append(chunk.page_content.strip())  # копим, приклеим к следующему
                continue  # переходим к следующему чанку
            merged.append(self._attach(pending, chunk))  # содержимое + накопленные заголовки
            pending = []  # накопитель освободился
        if pending:  # остались заголовки без содержимого
            merged.append(Document(page_content="\n".join(pending), metadata=chunks[-1].metadata))  # сохраняем их отдельным чанком
        return merged  # итоговый список

    def _is_heading(self, chunk: Document) -> bool:
        """Заголовок: короткий однострочный текст без точки в конце."""
        text = chunk.page_content.strip()  # текст без пробелов по краям
        is_short = len(text) < self.MAX_HEADING_LENGTH  # короткий?
        is_one_line = "\n" not in text  # одна строка (не список)?
        return is_short and is_one_line and not text.endswith(self.SENTENCE_END)  # и без точки в конце

    def _attach(self, headings: list[str], chunk: Document) -> Document:
        """Поставить накопленные заголовки перед текстом чанка."""
        if not headings:  # заголовков нет?
            return chunk  # чанк не меняем
        text = "\n".join([*headings, chunk.page_content])  # заголовки + текст через перенос строки
        return Document(page_content=text, metadata=chunk.metadata)  # новый чанк с теми же метаданными
