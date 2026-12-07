"""Маршрут POST /chat. Читать функцию ask_agent."""

from typing import Annotated  # тип параметра

from fastapi import APIRouter, Depends, HTTPException, status  # роутер, DI и коды ответа

from app.api.errors import AGENT_FAILED_DETAIL, STORE_UNAVAILABLE_DETAIL  # тексты ошибок в одном месте
from app.dependencies import get_chat_service, get_tracer  # зависимости из одного места
from app.dto.chat_request_dto import ChatRequestDto  # тело запроса
from app.dto.chat_response_dto import ChatResponseDto  # тело ответа
from app.services import ChatService  # сценарий чата
from core import TraceContext, Tracer  # метки трассы и трассировщик
from core.agent import AgentFailedError  # агент упал
from core.history import StoreUnavailableError  # история недоступна

router = APIRouter()  # маршруты чата


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
@router.post("/chat", response_model=ChatResponseDto)
def ask_agent(
    payload: ChatRequestDto,
    service: Annotated[ChatService, Depends(get_chat_service)],
    tracer: Annotated[Tracer, Depends(get_tracer)],
) -> ChatResponseDto:
    """Спросить агента: трасса с метками сессии и пользователя."""
    try:  # ошибки зависимостей переводим в коды, не теряя причину
        with tracer.context(_trace_context(payload)), tracer.span("api.chat", {"chat.question": payload.question}):  # метки + корневой шаг
            result = service.ask(payload.question, payload.session_id, tracer.callbacks())  # агент отвечает с историей
    except StoreUnavailableError as error:  # история отвалилась: это не вина агента
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=STORE_UNAVAILABLE_DETAIL) from error
    except AgentFailedError as error:  # модель или инструмент упали: 502 без внутренних деталей
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=AGENT_FAILED_DETAIL) from error
    return ChatResponseDto(answer=result.answer, steps=result.steps)  # ответ и журнал шагов


def _trace_context(payload: ChatRequestDto) -> TraceContext:
    """Метки трассы из запроса."""
    return TraceContext(session_id=payload.session_id, user_id=payload.user_id, tags=["api"])  # сессия, пользователь, тег
