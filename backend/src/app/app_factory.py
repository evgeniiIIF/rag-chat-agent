"""Сборка приложения FastAPI. Читать класс AppFactory."""

from collections.abc import AsyncIterator  # тип lifespan
from contextlib import asynccontextmanager  # lifespan как контекст

from fastapi import FastAPI  # само приложение

from app.chat_routes import ChatRoutes  # маршруты API
from app.chat_service import ChatService  # сценарий чата
from app.kc_agent_builder import KcAgentBuilder  # сборка агента по КЦ.docx
from core import LogConfigurator, Tracer, TracerFactory, get_settings  # логи, трассировка, настройки
from core.history import SessionStore  # SQLite-история сессий


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class AppFactory:
    """Собирает FastAPI: при старте индексирует документ и строит агента, при остановке досылает трассы."""

    # ГЛАВНЫЙ МЕТОД: приложение с маршрутами и жизненным циклом.
    def create(self) -> FastAPI:
        """Приложение для uvicorn."""
        return self._with_routes(FastAPI(title="КЦ-агент", lifespan=self._lifespan))  # приложение + маршруты

    # ДЕТАЛИ: ниже фасада.
    def _with_routes(self, app: FastAPI) -> FastAPI:
        """Подключить маршруты."""
        app.include_router(ChatRoutes().router())  # маршруты /chat, /session/* и /health
        return app  # готовое приложение

    @asynccontextmanager  # lifespan: до yield старт, после yield остановка
    async def _lifespan(self, app: FastAPI) -> AsyncIterator[None]:
        """Старт: логи, трассировка, агент. Остановка: дослать трассы."""
        tracer = self._startup(app)  # собрать всё нужное
        try:  # пока сервис работает
            yield  # приложение обслуживает запросы
        finally:  # при остановке
            tracer.flush()  # дослать накопленные трассы

    def _startup(self, app: FastAPI) -> Tracer:
        """Логи, трассировщик и агент кладём в состояние приложения."""
        settings = get_settings()  # настройки из .env
        LogConfigurator().configure(settings.log_level)  # логи с trace_id
        tracer = TracerFactory.create(settings)  # трассировщик по флагам
        tracer.enable()  # включить трассировку
        app.state.tracer = tracer  # доступен из маршрутов
        store = SessionStore(settings.session_db_path, settings.session_ttl_hours)  # история в SQLite
        store.purge_expired()  # убрать сессии, истёкшие пока сервис лежал
        app.state.session_store = store  # доступен из маршрутов истории
        app.state.chat_service = ChatService(KcAgentBuilder(settings, tracer).build(), store)  # агент по документу в сценарии с историей
        return tracer  # нужен для досылки при остановке
