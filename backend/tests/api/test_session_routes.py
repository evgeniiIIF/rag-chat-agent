from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import api_router
from app.dependencies import Dependencies
from app.repositories import SessionStore
from core import NoopTracer


class ChatServiceStub:
    """Маршрутам истории сценарий чата не нужен: подставляем пустышку."""


def make_client(store: SessionStore) -> TestClient:
    app = FastAPI()
    app.state.dependencies = Dependencies(tracer=NoopTracer(), session_store=store, chat_service=ChatServiceStub())
    app.include_router(api_router)
    return TestClient(app)


def make_store(tmp_path: Path) -> SessionStore:
    return SessionStore(tmp_path / "history.sqlite3")


def test_history_of_unknown_session_is_empty(tmp_path: Path) -> None:
    with make_client(make_store(tmp_path)) as client:
        response = client.get("/session/history", params={"session_id": "unknown"})

    assert response.status_code == 200
    assert response.json() == {"session_id": "unknown", "messages": []}


def test_history_returns_turns_and_steps(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.append("s1", "Вопрос", "Ответ", ["поиск", "ответ"])

    with make_client(store) as client:
        response = client.get("/session/history", params={"session_id": "s1"})

    assert response.status_code == 200
    assert response.json() == {
        "session_id": "s1",
        "messages": [
            {"role": "user", "content": "Вопрос", "steps": []},
            {"role": "assistant", "content": "Ответ", "steps": ["поиск", "ответ"]},
        ],
    }


def test_reset_is_idempotent(tmp_path: Path) -> None:
    store = make_store(tmp_path)
    store.append("s1", "Вопрос", "Ответ", [])

    with make_client(store) as client:
        first = client.post("/session/reset", params={"session_id": "s1"})
        second = client.post("/session/reset", params={"session_id": "s1"})
        history = client.get("/session/history", params={"session_id": "s1"})

    assert first.status_code == 200
    assert first.json() == {"status": "ok"}
    assert second.status_code == 200
    assert second.json() == {"status": "ok"}
    assert history.json() == {"session_id": "s1", "messages": []}


def test_session_routes_reject_invalid_session_id(tmp_path: Path) -> None:
    with make_client(make_store(tmp_path)) as client:
        bad_history = client.get("/session/history", params={"session_id": "bad id"})
        bad_reset = client.post("/session/reset", params={"session_id": "bad id"})
        missing = client.get("/session/history")

    assert bad_history.status_code == 422
    assert bad_reset.status_code == 422
    assert missing.status_code == 422
