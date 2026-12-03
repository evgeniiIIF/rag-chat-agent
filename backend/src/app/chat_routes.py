"""Маршруты API. Читать класс ChatRoutes."""

from typing import Annotated  # тип параметра запроса

from fastapi import APIRouter, HTTPException, Query, Request, status  # роутер, ошибка шлюза, query и коды ответов

from app.chat_history import ChatHistory, HistoryMessage, ResetResponse  # DTO истории
from app.chat_request import SESSION_ID_PATTERN, ChatRequest  # тело запроса и общий формат id сессии
from app.chat_response import ChatResponse, HealthResponse  # тела ответов
from core import TraceContext  # метки трассы
from core.history import StoreUnavailableError  # история недоступна

# session_id в query: та же проверка, что у ChatRequest
SessionQuery = Annotated[str, Query(min_length=1, max_length=64, pattern=SESSION_ID_PATTERN)]


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ChatRoutes:
    """POST /chat, история и сброс сессии, GET /health."""

    # ГЛАВНЫЙ МЕТОД: собрать маршруты.
    def router(self) -> APIRouter:
        """Роутер со всеми маршрутами приложения."""
        router = APIRouter()  # пустой роутер
        router.add_api_route("/chat", self._chat, methods=["POST"], response_model=ChatResponse)  # вопрос к агенту
        router.add_api_route("/session/history", self._history, methods=["GET"], response_model=ChatHistory)  # история
        router.add_api_route("/session/reset", self._reset, methods=["POST"], response_model=ResetResponse)  # сброс
        router.add_api_route("/health", self._health, methods=["GET"], response_model=HealthResponse)  # проверка живости
        router.add_api_route("/health/readiness", self._readiness, methods=["GET"], response_model=HealthResponse)  # проверка готовности
        return router  # готовый роутер

    # ДЕТАЛИ: ниже фасада.
    def _chat(self, payload: ChatRequest, request: Request) -> ChatResponse:
        """Спросить агента: трасса с метками сессии и пользователя."""
        tracer = request.app.state.tracer  # трассировщик из состояния приложения
        try:  # ошибку агента превращаем в HTTP-ответ, но без потери причины
            with tracer.context(self._trace_context(payload)), tracer.span("api.chat", {"chat.question": payload.question}):  # метки + корневой шаг
                result = request.app.state.chat_service.ask(payload.question, payload.session_id, tracer.callbacks())  # агент отвечает с историей
        except StoreUnavailableError as error:  # история отвалилась: это не вина агента
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="История недоступна") from error
        except Exception as error:  # прочие ошибки агента: наружу без внутренних деталей
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Агент не смог ответить") from error
        return ChatResponse(answer=result.answer, steps=result.steps)  # ответ и журнал шагов

    def _history(self, request: Request, session_id: SessionQuery) -> ChatHistory:
        """Вернуть историю сессии в хронологическом порядке."""
        turns = request.app.state.session_store.history(session_id)  # реплики из SQLite
        messages = [HistoryMessage(role=turn.role, content=turn.content, steps=turn.steps) for turn in turns]  # домен -> DTO
        return ChatHistory(session_id=session_id, messages=messages)  # ответ API

    def _reset(self, request: Request, session_id: SessionQuery) -> ResetResponse:
        """Удалить историю сессии; неизвестная сессия тоже ok."""
        request.app.state.session_store.reset(session_id)  # идемпотентное удаление
        return ResetResponse()  # всегда ok

    def _health(self) -> HealthResponse:
        """Сервис жив."""
        return HealthResponse(status="ok")  # простой ответ без похода в зависимости

    def _readiness(self, request: Request) -> HealthResponse:
        """Сервис готов отвечать: история отвечает, иначе 503."""
        try:  # отдельный код ответа, чтобы compose отличал старт от поломки
            request.app.state.session_store.ping()
        except StoreUnavailableError as error:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="История недоступна") from error
        return HealthResponse(status="ready")  # зависимости отвечают

    def _trace_context(self, payload: ChatRequest) -> TraceContext:
        """Метки трассы из запроса."""
        return TraceContext(session_id=payload.session_id, user_id=payload.user_id, tags=["api"])  # сессия, пользователь, тег
