"""Healthcheck: живость и готовность. Читать функции health и readiness."""

from typing import Annotated  # тип параметра

from fastapi import APIRouter, Depends, HTTPException, status  # роутер, DI и коды ответа

from app.api.errors import STORE_UNAVAILABLE_DETAIL  # текст ошибки в одном месте
from app.dependencies import get_session_store  # хранилище истории
from app.dto.health_response_dto import HealthResponseDto  # тело ответа
from app.repositories import SessionStore  # тип зависимости
from core.history import StoreUnavailableError  # история недоступна

router = APIRouter()  # маршруты проверок


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
@router.get("/health", response_model=HealthResponseDto)
def health() -> HealthResponseDto:
    """Сервис жив."""
    return HealthResponseDto(status="ok")  # простой ответ без похода в зависимости


@router.get("/health/readiness", response_model=HealthResponseDto)
def readiness(store: Annotated[SessionStore, Depends(get_session_store)]) -> HealthResponseDto:
    """Сервис готов отвечать: история отвечает, иначе 503."""
    try:  # отдельный код ответа, чтобы compose отличал старт от поломки
        store.ping()
    except StoreUnavailableError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=STORE_UNAVAILABLE_DETAIL) from error
    return HealthResponseDto(status="ready")  # зависимости отвечают
