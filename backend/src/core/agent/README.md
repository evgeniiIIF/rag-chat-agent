# core/agent

## Логика

1. Что делает — собирает агента на LangGraph и прогоняет вопрос с историей: агент сам решает, искать ли в документе, сколько раз и когда отвечать.
2. Entry point — `rag_agent.py:RagAgent.ask()`. Пошаговый поток — `rag_agent.py:RagAgent.stream()`.
3. Вход → Выход:
   - вход: вопрос, история `list[ChatTurn]`, callbacks трассировки, чат-модель, инструменты, system prompt, `history_limit`;
   - выход: `AgentResult` с итоговым `answer` и журналом `steps`, либо `AgentFailedError` при падении модели или инструмента.
   - конфигурация: этот пакет `.env` не читает. `history_limit` приходит из `Settings.session_history_limit` (`SESSION_HISTORY_LIMIT`, по умолчанию 30 реплик), `top_k` — из `Settings.rag_top_k` (`RAG_TOP_K`).
   - когда читается: один раз на старте приложения в `create_kc_agent()`, не при `docker build`.
4. Цепочка вызовов:
   1. `RagAgent.__init__` — `create_agent(модель, инструменты, system_prompt)` даёт готовый граф «модель ↔ инструмент». Своего цикла не пишем — это готовое решение LangGraph.
   2. `ask()` — вызывает `stream()` и отдаёт поток шагов в `_collect()`.
   3. `stream()` — `ConversationBuilder.build(история)` добавляет последние N реплик, следом `HumanMessage(вопрос)`.
   4. `stream()` — `graph.stream(..., stream_mode="updates")` отдаёт шаги, `callbacks` уходят в трассировку.
   5. `_collect()` — на каждый шаг `StepPrinter.render()` пишет строку журнала, `_answer_of()` запоминает последний `AIMessage` без `tool_calls`.
   6. `SearchToolFactory.create()` — до вопроса: `VectorStore.as_retriever(k=top_k)` через `create_retriever_tool` становится инструментом агента.
   7. `GraphDumper.dump()` — до вопроса: `graph_mermaid()` перезаписывает `.artifacts/agent_graph.md`.
   8. `ask()` — оборачивает работу графа: любое исключение библиотеки превращается в `AgentFailedError` (с типом причины в тексте) и пишется в лог через `logger.exception`; текст ошибки провайдера наружу не уходит. Роут отвечает 502.
5. Файлы:
   - `rag_agent.py` — фасад `RagAgent`: `ask`, `stream`, `graph_mermaid`, склейка ответа.
   - `conversation_builder.py` — `ConversationBuilder.build`: реплики → `HumanMessage`/`AIMessage`, обрезка до лимита.
   - `step_printer.py` — `StepPrinter.render`: строка на сообщение, длинный текст режется до 300 символов.
   - `search_tool_factory.py` — `SearchToolFactory.create`: retriever → `BaseTool` с именем и описанием.
   - `graph_dumper.py` — `GraphDumper.dump`: mermaid-схема в файл `.artifacts/agent_graph.md`.
   - `agent_failed_error.py` — `AgentFailedError`: единая ошибка агента для API.
   - `agent_result.py` — `AgentResult`: `answer` + `steps`.
   - `graph_update.py` — `NodeUpdate`/`GraphUpdate`: форма шага `stream_mode="updates"`.
   - `__init__.py` — публичный интерфейс пакета.
