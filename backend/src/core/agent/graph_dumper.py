"""Выгрузка схемы графа в файл. Читать класс GraphDumper."""

from __future__ import annotations  # отложенные аннотации типов

from pathlib import Path  # путь к файлу


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class GraphDumper:
    """Пишет схему графа агента в .artifacts/agent_graph.md (mermaid, открывается в VS Code и GitHub)."""

    # ГЛАВНЫЙ МЕТОД: текст mermaid -> файл -> путь к нему.
    def dump(self, mermaid: str) -> Path:
        """Перезаписать файл актуальной схемой."""
        return self._write(f"# Граф агента\n\n```mermaid\n{mermaid}\n```\n")  # markdown со схемой

    def __init__(self, target: Path = Path(".artifacts/agent_graph.md")) -> None:
        """Запомнить, куда писать (папка .artifacts в .gitignore)."""
        self._target = target  # путь к файлу

    # ДЕТАЛИ: ниже фасада.
    def _write(self, text: str) -> Path:
        """Сохранить текст в файл."""
        self._target.parent.mkdir(parents=True, exist_ok=True)  # создать папку, если её нет
        self._target.write_text(text, encoding="utf-8")  # записать файл
        return self._target  # путь к файлу
