"""Тело ответа /chat. Читать класс ChatResponse."""

from pydantic import BaseModel  # модель данных


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ChatResponse(BaseModel):
    """Ответ агента и журнал его шагов."""

    answer: str  # итоговый ответ
    steps: list[str]  # шаги агента: решение, поиск, результат, ответ


class HealthResponse(BaseModel):
    """Состояние сервиса для healthcheck compose и Docker."""

    status: str  # ok — живой; ready — база истории отвечает
