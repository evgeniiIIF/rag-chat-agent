from pathlib import Path

import pytest

from app.repositories import SessionStore
from app.services import ChatService
from core.agent import AgentResult
from core.history import ChatTurn


class StubAgent:
    """Фейковый агент: запоминает вопрос, историю и callbacks."""

    def __init__(self, result: AgentResult | None = None, error: Exception | None = None) -> None:
        self.result = result
        self.error = error
        self.calls: list[tuple[str, list[ChatTurn], list | None]] = []

    def ask(
        self,
        question: str,
        history: list[ChatTurn],
        callbacks: list | None = None,
    ) -> AgentResult:
        self.calls.append((question, list(history), callbacks))
        if self.error is not None:
            raise self.error
        if self.result is None:
            raise AssertionError("fake agent has no result")
        return self.result


def make_service(
    tmp_path: Path,
    *,
    result: AgentResult | None = None,
    error: Exception | None = None,
) -> tuple[ChatService, SessionStore, StubAgent]:
    store = SessionStore(tmp_path / "history.sqlite3")
    agent = StubAgent(result, error)
    return ChatService(agent, store), store, agent


def test_ask_returns_agent_result_and_saves_pair(tmp_path: Path) -> None:
    result = AgentResult(answer="С 2017 года.", steps=["Нашёл фрагмент"])
    service, store, _ = make_service(tmp_path, result=result)

    assert service.ask("С какого года?", "s1", callbacks=[]) is result
    assert store.history("s1") == [
        ChatTurn(role="user", content="С какого года?", steps=[]),
        ChatTurn(role="assistant", content="С 2017 года.", steps=["Нашёл фрагмент"]),
    ]


def test_ask_passes_question_history_and_callbacks_to_agent(tmp_path: Path) -> None:
    callbacks: list = []
    service, store, agent = make_service(tmp_path, result=AgentResult(answer="ok", steps=[]))
    store.append("s1", "Старый вопрос", "Старый ответ", ["шаг"])

    service.ask("Новый вопрос", "s1", callbacks=callbacks)

    question, history, sent_callbacks = agent.calls[0]
    assert question == "Новый вопрос"
    assert [turn.content for turn in history] == ["Старый вопрос", "Старый ответ"]
    assert sent_callbacks is callbacks


def test_ask_does_not_save_pair_when_agent_fails(tmp_path: Path) -> None:
    service, store, _ = make_service(tmp_path, error=RuntimeError("agent down"))

    with pytest.raises(RuntimeError, match="agent down"):
        service.ask("Вопрос", "s1", callbacks=[])

    assert store.history("s1") == []
