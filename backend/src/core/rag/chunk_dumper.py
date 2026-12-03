"""Выгрузка чанков в читаемый файл. Читать класс ChunkDumper."""

from __future__ import annotations  # отложенные аннотации типов

from pathlib import Path  # путь к файлу

from langchain_core.documents import Document  # чанк документа


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ChunkDumper:
    """Пишет все чанки в .artifacts/chunks.md, чтобы их можно было прочитать глазами."""

    # ГЛАВНЫЙ МЕТОД: чанки -> markdown-файл -> путь к нему.
    def dump(self, chunks: list[Document]) -> Path:
        """Перезаписать файл актуальными чанками."""
        return self._write(self._render(chunks))  # текст -> файл

    def __init__(self, target: Path = Path(".artifacts/chunks.md")) -> None:
        """Запомнить, куда писать (папка .artifacts в .gitignore)."""
        self._target = target  # путь к файлу выгрузки

    # ДЕТАЛИ: ниже фасада.
    def _render(self, chunks: list[Document]) -> str:
        """Все чанки одним markdown-текстом."""
        sections = [self._section(number, chunk) for number, chunk in enumerate(chunks, start=1)]  # блок на каждый чанк
        return f"# Чанки ({len(chunks)})\n\n" + "\n\n".join(sections) + "\n"  # заголовок + блоки

    def _section(self, number: int, chunk: Document) -> str:
        """Один чанк: номер, длина, текст."""
        return f"## Чанк {number} · {len(chunk.page_content)} симв.\n\n{chunk.page_content}"  # заголовок блока и текст

    def _write(self, text: str) -> Path:
        """Сохранить текст в файл."""
        self._target.parent.mkdir(parents=True, exist_ok=True)  # создать папку, если её нет
        self._target.write_text(text, encoding="utf-8")  # записать файл
        return self._target  # путь к файлу
