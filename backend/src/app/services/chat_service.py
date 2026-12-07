"""Сценарий чата: история -> агент -> сохранение пары. Читать класс ChatService."""

from langchain_core.callbacks import BaseCallbackHandler  # тип callback-обработчика

from core.agent import AgentResult, RagAgent  # результат и сам агент
from core.history import SessionRepository  # порт хранилища, не SQLite


# ─────────────────────────────────────────────────────────────
# ФАСАД: единственное место, куда смотреть.
# ─────────────────────────────────────────────────────────────
class ChatService:
    """Собирает контекст, спрашивает агента и сохраняет успешную пару."""

    def __init__(self, agent: RagAgent, store: SessionRepository) -> None:
        """Запомнить агента и хранилище; лимит контекста держит агент."""
        self._agent = agent
        self._store = store

    def ask(
        self,
        question: str,
        session_id: str,
        callbacks: list[BaseCallbackHandler] | None = None,
    ) -> AgentResult:
        """Ответить с учётом истории и сохранить пару только при успехе."""
        history = self._store.history(session_id)  # вся история сессии: лимит режет ConversationBuilder
        result = self._agent.ask(question, history, callbacks)  # ошибка агента летит наверх как AgentFailedError
        self._store.append(session_id, question, result.answer, result.steps)  # одна транзакция на пару
        return result
