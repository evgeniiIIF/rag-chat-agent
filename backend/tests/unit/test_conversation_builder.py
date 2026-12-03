from langchain_core.messages import AIMessage, HumanMessage

from core.agent.conversation_builder import ConversationBuilder
from core.history import ChatTurn


def test_build_maps_user_and_assistant_messages() -> None:
    history = [
        ChatTurn(role="user", content="Первый вопрос"),
        ChatTurn(role="assistant", content="Первый ответ", steps=["поиск"]),
    ]

    messages = ConversationBuilder().build(history)

    assert [type(message) for message in messages] == [HumanMessage, AIMessage]
    assert [message.content for message in messages] == ["Первый вопрос", "Первый ответ"]


def test_build_keeps_only_last_limit_turns() -> None:
    history = [ChatTurn(role="user", content=f"turn-{index}") for index in range(40)]

    messages = ConversationBuilder(limit=30).build(history)

    assert len(messages) == 30
    assert messages[0].content == "turn-10"
    assert messages[-1].content == "turn-39"


def test_build_returns_empty_for_empty_history() -> None:
    assert ConversationBuilder().build([]) == []
