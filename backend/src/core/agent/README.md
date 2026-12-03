# core/agent

Агент на LangGraph: сам решает, искать ли в документе, сколько раз и когда отвечать.

## Логика (граф)

```text
`RagAgent.ask(вопрос, история, callbacks)`
 ├─ `stream()` — `ConversationBuilder.build(история)` + `HumanMessage(вопрос)` → `create_agent(...).stream(stream_mode="updates")`
 └─ `_collect(updates)` — по шагам графа
     ├─ `StepPrinter.render(update)` — строка журнала на каждое сообщение: решение, вызов инструмента, результат, ответ
     └─ `_answer_of(update)` — последний `AIMessage` без `tool_calls` = итоговый ответ
```

Как собирается: `kc_agent_builder` → `SearchToolFactory.create(store, top_k, name, description)` → `create_agent(модель, [инструмент], system_prompt)`.

Ошибки: исключения модели/инструмента не глотаются — `stream` пробрасывает их в `/chat`, роут отвечает 502.

Почему готовое: граф, цикл «модель ↔ инструмент» и retriever-инструмент дают `langchain.agents.create_agent` и `create_retriever_tool`; своего — только печать шагов и склейка ответа.

## Файлы

- `rag_agent.py` — `RagAgent`: `ask` (ответ + шаги), `stream` (шаги по одному), `graph_mermaid`.
- `conversation_builder.py` — `ConversationBuilder.build`: последние N реплик → `HumanMessage`/`AIMessage`.
- `step_printer.py` — `StepPrinter.render`: человекочитаемая строка, длинный текст режется до 300 символов.
- `search_tool_factory.py` — `SearchToolFactory.create`: `VectorStore.as_retriever(k=top_k)` → `BaseTool`.
- `graph_dumper.py` — `GraphDumper.dump`: mermaid-схема в `.artifacts/agent_graph.md`.
- `agent_result.py` — `AgentResult`: `answer` + `steps`.
- `graph_update.py` — `NodeUpdate`/`GraphUpdate`: форма шага `stream_mode="updates"`.
