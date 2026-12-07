from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import api_router
from app.dependencies import Dependencies
from app.dto.chat_request_dto import QUESTION_MAX_CHARS
from core import NoopTracer
from core.agent import AgentFailedError, AgentResult
from core.history import StoreUnavailableError


class RecordingChatService:
    """Фейковый сервис: запоминает вызов и возвращает заранее заданный результат."""

    def __init__(self, result: AgentResult | None = None, error: Exception | None = None) -> None:
        self.result = result
        self.error = error
        self.calls: list[tuple[tuple, dict]] = []

    def ask(self, *args, **kwargs) -> AgentResult:
        self.calls.append((args, kwargs))
        if self.error is not None:
            raise self.error
        if self.result is None:
            raise AssertionError("fake service has no result")
        return self.result


class StubStore:
    """Фейковое хранилище: только ping, чтобы проверить readiness."""

    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.pings = 0

    def ping(self) -> None:
        self.pings += 1
        if self.error is not None:
            raise self.error


def make_client(service: RecordingChatService, store: StubStore | None = None) -> TestClient:
    app = FastAPI()
    app.state.dependencies = Dependencies(tracer=NoopTracer(), session_store=store if store is not None else StubStore(), chat_service=service)
    app.include_router(api_router)
    return TestClient(app)


def test_chat_returns_answer_and_steps() -> None:
    service = RecordingChatService(AgentResult(answer="С 2017 года.", steps=["Нашёл фрагмент", "Сформировал ответ"]))

    with make_client(service) as client:
        response = client.post(
            "/chat",
            json={"question": "С какого года?", "session_id": "session-1", "user_id": "user-1"},
        )

    assert response.status_code == 200
    assert response.json() == {"answer": "С 2017 года.", "steps": ["Нашёл фрагмент", "Сформировал ответ"]}
    assert service.calls[0][0][0] == "С какого года?"


def test_chat_rejects_blank_question() -> None:
    for question in ("", "   "):
        service = RecordingChatService(AgentResult(answer="x", steps=[]))

        with make_client(service) as client:
            response = client.post("/chat", json={"question": question, "session_id": "session-1"})

        assert response.status_code == 422
        assert service.calls == []


def test_chat_rejects_too_long_question() -> None:
    service = RecordingChatService(AgentResult(answer="x", steps=[]))

    with make_client(service) as client:
        response = client.post("/chat", json={"question": "x" * (QUESTION_MAX_CHARS + 1), "session_id": "session-1"})

    assert response.status_code == 422
    assert service.calls == []


def test_chat_returns_502_when_agent_fails() -> None:
    service = RecordingChatService(error=AgentFailedError("RuntimeError"))

    with make_client(service) as client:
        response = client.post("/chat", json={"question": "С какого года?", "session_id": "session-1"})

    assert response.status_code == 502
    assert response.json()["detail"]
    assert "steps" not in response.json()


def test_health_returns_ok() -> None:
    with make_client(RecordingChatService()) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_reports_ready_when_history_answers() -> None:
    store = StubStore()

    with make_client(RecordingChatService(), store) as client:
        response = client.get("/health/readiness")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    assert store.pings == 1


def test_readiness_returns_503_when_history_is_unavailable() -> None:
    with make_client(RecordingChatService(), StubStore(StoreUnavailableError("disk"))) as client:
        response = client.get("/health/readiness")

    assert response.status_code == 503
    assert response.json()["detail"] == "История недоступна"
