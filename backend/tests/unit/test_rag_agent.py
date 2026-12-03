from collections.abc import Iterator
from typing import Any

import pytest
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage

from core.agent import RagAgent
from core.history import ChatTurn

UPDATES: list[dict[str, Any]] = [
    {"model": {"messages": [AIMessage(content="", tool_calls=[{"name": "search_document", "args": {}, "id": "1", "type": "tool_call"}])]}},
    {"tools": {"messages": []}},
    {"model": {"messages": [AIMessage(content="Ответ")]}},
]


class FakeGraph:
    """Граф-заглушка: отдаёт заранее заданные шаги и запоминает вход."""

    def __init__(self, updates: list[dict[str, Any]]) -> None:
        self.updates = updates
        self.sent: dict[str, Any] = {}
        self.config: dict[str, Any] = {}

    def stream(self, state: dict[str, Any], config: dict[str, Any], stream_mode: str) -> Iterator[dict[str, Any]]:
        self.sent = state
        self.config = config
        assert stream_mode == "updates"
        return iter(self.updates)

    def get_graph(self) -> "FakeGraphView":
        return FakeGraphView()


class FakeGraphView:
    def draw_mermaid(self) -> str:
        return "graph TD; model --> tools"


@pytest.fixture
def graph(monkeypatch: pytest.MonkeyPatch) -> FakeGraph:
    """Подменить create_agent заглушкой: сеть и модели в юнит-тесте не нужны."""
    fake = FakeGraph(UPDATES)
    monkeypatch.setattr("core.agent.rag_agent.create_agent", lambda *args, **kwargs: fake)
    return fake


def make_agent() -> RagAgent:
    return RagAgent(chat_model=None, tools=[], system_prompt="правила")  # type: ignore[arg-type]


def test_ask_returns_last_answer_and_step_log(graph: FakeGraph) -> None:
    result = make_agent().ask("С какого года?")

    assert result.answer == "Ответ"
    assert result.steps[0].startswith("[model] решил вызвать: search_document")
    assert result.steps[-1] == "[model] ответ: Ответ"


def test_stream_passes_history_question_and_callbacks(graph: FakeGraph) -> None:
    history = [ChatTurn(role="user", content="старый вопрос", steps=[]), ChatTurn(role="assistant", content="старый ответ", steps=[])]
    callbacks: list[Any] = []

    list(make_agent().stream("новый вопрос", history, callbacks))

    sent: list[AnyMessage] = graph.sent["messages"]
    assert [message.content for message in sent] == ["старый вопрос", "старый ответ", "новый вопрос"]
    assert isinstance(sent[-1], HumanMessage)
    assert graph.config == {"callbacks": callbacks}


def test_stream_sends_empty_callbacks_when_not_given(graph: FakeGraph) -> None:
    list(make_agent().stream("вопрос"))

    assert graph.config == {"callbacks": []}


def test_ask_returns_empty_answer_when_model_only_calls_tools(graph: FakeGraph) -> None:
    graph.updates = [{"model": {"messages": [AIMessage(content="", tool_calls=[{"name": "search_document", "args": {}, "id": "1", "type": "tool_call"}])]}}]

    assert make_agent().ask("вопрос").answer == ""


def test_ask_keeps_previous_answer_when_step_has_no_answer(graph: FakeGraph) -> None:
    graph.updates = [{"model": {"messages": [AIMessage(content="первый")]}}, {"tools": {"messages": []}}]

    assert make_agent().ask("вопрос").answer == "первый"


def test_graph_mermaid_returns_schema_text(graph: FakeGraph) -> None:
    assert make_agent().graph_mermaid() == "graph TD; model --> tools"
