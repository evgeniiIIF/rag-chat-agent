from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from core.agent import StepPrinter


def call(name: str, args: dict[str, object]) -> dict[str, object]:
    """Вызов инструмента в форме LangChain."""
    return {"name": name, "args": args, "id": "1", "type": "tool_call"}


def test_render_describes_tool_call_result_and_answer() -> None:
    update = {
        "model": {"messages": [AIMessage(content="", tool_calls=[call("search_document", {"query": "долг"})])]},
        "tools": {"messages": [ToolMessage(content="фрагмент", tool_call_id="1")]},
        "model_1": {"messages": [AIMessage(content="Ответ по документу")]},
    }

    lines = StepPrinter().render(update).splitlines()

    assert lines == [
        "[model] решил вызвать: search_document({'query': 'долг'})",
        "[tools] результат поиска (8 симв.): фрагмент",
        "[model_1] ответ: Ответ по документу",
    ]


def test_render_shortens_long_text_with_newlines() -> None:
    text = "а" * 400 + "\nвторая строка"

    rendered = StepPrinter().render({"tools": {"messages": [ToolMessage(content=text, tool_call_id="1")]}})

    assert rendered.endswith("…")
    assert "\n" not in rendered
    assert len(rendered) < len(text)


def test_render_returns_empty_text_for_empty_update() -> None:
    assert StepPrinter().render({}) == ""


def test_render_skips_nodes_without_messages() -> None:
    assert StepPrinter().render({"node": {}}) == ""


def test_render_keeps_plain_user_message_as_answer() -> None:
    assert StepPrinter().render({"node": {"messages": [HumanMessage(content="вопрос")]}}) == "[node] ответ: вопрос"
