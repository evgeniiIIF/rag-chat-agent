"""Сборка приложения FastAPI. Читать функцию create_app."""

import asyncio  # блокирующий старт уводим из event loop
from collections.abc import AsyncIterator  # тип lifespan
from contextlib import asynccontextmanager  # lifespan как контекст

from fastapi import FastAPI  # само приложение

from app.api import api_router  # все маршруты
from app.dependencies import Dependencies  # собранные зависимости
from app.kc_agent import create_kc_agent  # агент по КЦ.docx
from app.repositories import SessionStore  # SQLite-история сессий
from app.services import ChatService  # сценарий чата
from core import LogConfigurator, Settings, Tracer, TracerFactory, get_settings  # логи, трассировка, настройки


# ─────────────────────────────────────────────────────────────
# ГЛАВНАЯ ФУНКЦИЯ: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
def create_app() -> FastAPI:
    """Приложение для uvicorn: маршруты и жизненный цикл."""
    app = FastAPI(title="КЦ-агент", lifespan=lifespan)  # приложение с жизненным циклом
    app.include_router(api_router)  # маршруты /chat, /session/*, /health
    return app  # готовое приложение


# ─────────────────────────────────────────────────────────────
# ЖИЗНЕННЫЙ ЦИКЛ: старт до yield, остановка после.
# ─────────────────────────────────────────────────────────────
@asynccontextmanager  # async context manager для lifespan
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Старт: логи, трассировка, агент. Остановка: дослать трассы."""
    dependencies = await asyncio.to_thread(_start, app)  # индексация и SQLite блокируют поток, не loop
    try:  # пока сервис работает
        yield  # приложение обслуживает запросы
    finally:  # при остановке
        await asyncio.to_thread(dependencies.tracer.flush)  # дослать накопленные трассы


# ─────────────────────────────────────────────────────────────
# ДЕТАЛИ: ниже фасада.
# ─────────────────────────────────────────────────────────────
def _start(app: FastAPI) -> Dependencies:
    """Собрать зависимости и положить их в состояние приложения."""
    settings = get_settings()  # настройки из .env
    LogConfigurator().configure(settings.log_level)  # логи с trace_id
    tracer = _tracer(settings)  # трассировщик по флагам
    store = _session_store(settings)  # история в SQLite
    agent = create_kc_agent(settings, tracer)  # агент по документу КЦ
    dependencies = Dependencies(tracer=tracer, session_store=store, chat_service=ChatService(agent, store))  # всё для маршрутов
    app.state.dependencies = dependencies  # единственная точка, откуда зависимости берёт DI
    return dependencies  # нужен для досылки трасс при остановке


def _tracer(settings: Settings) -> Tracer:
    """Трассировщик по флагам .env."""
    tracer = TracerFactory.create(settings)  # по флагам TRACING_ENABLED/PHOENIX/LANGFUSE
    tracer.enable()  # включить трассировку
    return tracer


def _session_store(settings: Settings) -> SessionStore:
    """История сессий: убрать то, что истекло, пока сервис лежал."""
    store = SessionStore(settings.session_db_path, settings.session_ttl_hours)  # файл и TTL из .env
    store.purge_expired()  # просроченные сессии не копим
    return store
