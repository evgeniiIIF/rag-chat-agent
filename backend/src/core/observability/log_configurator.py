"""Настройка логов с trace_id. Читать класс LogConfigurator."""

from __future__ import annotations  # отложенные аннотации типов

import logging  # стандартные логи

from core.observability.trace_id_log_filter import TraceIdLogFilter  # фильтр с trace_id


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class LogConfigurator:
    """Настраивает логи: в каждой строке trace_id, шумные библиотеки приглушены."""

    FORMAT = "%(asctime)s %(levelname)s %(name)s [trace=%(trace_id)s] %(message)s"  # формат строки лога
    NOISY = ("docling", "httpx", "httpx2", "httpcore", "openai", "urllib3")  # болтливые библиотеки

    # ГЛАВНЫЙ МЕТОД: уровень -> настроенные логи без шума.
    def configure(self, level: str) -> None:
        """Включить логи с trace_id и приглушить шум."""
        self._quiet_noisy(self._basic_config(level))  # настроить, затем приглушить

    # ДЕТАЛИ: ниже фасада.
    def _basic_config(self, level: str) -> str:
        """Общая настройка: уровень, формат, вывод; возвращает уровень."""
        logging.basicConfig(level=level, format=self.FORMAT, handlers=[self._handler()])  # уровень + формат + вывод
        return level  # уровень нужен следующему шагу

    def _quiet_noisy(self, level: str) -> None:
        """Шумные библиотеки только с WARNING; при DEBUG ничего не прячем."""
        if level.upper() == "DEBUG":  # отладка: нужно видеть всё
            return  # ничего не приглушаем
        for name in self.NOISY:  # по всем болтливым библиотекам
            logging.getLogger(name).setLevel(logging.WARNING)  # только предупреждения и ошибки

    def _handler(self) -> logging.Handler:
        """Вывод в stderr с фильтром trace_id."""
        handler = logging.StreamHandler()  # вывод в stderr
        handler.addFilter(TraceIdLogFilter())  # дописывать trace_id в записи
        return handler  # готовый обработчик
