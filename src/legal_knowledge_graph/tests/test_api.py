"""Chat API: dựng chatbot lúc khởi động (cấu hình sai thì không lên) và CORS theo cấu hình.
Không gọi LLM: chỉ dựng đối tượng, Neo4j và Gemini đều kết nối lười."""

import contextlib
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from core import config
from core.api.app import app
from core.chat import container
from core.chat.models import ChatResponse


@pytest.fixture
def fresh_service(monkeypatch):
    monkeypatch.setattr(container, "_default_service", None)


def test_startup_builds_chat_service(fresh_service):
    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        assert container._default_service is not None


def test_bad_llm_config_stops_server_at_startup(fresh_service, monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "claude")
    with pytest.raises(ValueError, match="LKG_LLM_PROVIDER"):
        with TestClient(app):
            pass


@pytest.mark.parametrize("origin, allowed", [("http://localhost:5173", True), ("https://evil.example", False)])
def test_cors_follows_configured_origins(origin, allowed):
    client = TestClient(app)  # không vào context -> không chạy lifespan
    response = client.options("/api/chat", headers={"Origin": origin, "Access-Control-Request-Method": "POST"})
    assert (response.headers.get("access-control-allow-origin") == origin) is allowed


@pytest.mark.parametrize("thread_id", ["x/../../pwned", "a b", "a\\b", "x" * 65])
def test_malformed_thread_id_is_rejected(thread_id):
    response = TestClient(app).post("/api/chat", json={"question": "hỏi", "thread_id": thread_id})
    assert response.status_code == 422


def test_shutdown_closes_the_neo4j_connection(fresh_service, monkeypatch):
    closed = []
    monkeypatch.setattr(container, "close_connection", lambda: closed.append(True), raising=False)
    with TestClient(app):
        pass
    assert closed == [True]


def _read_stream(monkeypatch, ask, question="hỏi"):
    monkeypatch.setattr(container, "get_chat_service", lambda: SimpleNamespace(ask=ask))
    response = TestClient(app).post("/api/chat/stream", json={"question": question, "thread_id": "t1"})
    events = [block.split("\n", 1) for block in response.text.split("\n\n") if block]
    return response, [(name.removeprefix("event: "), json.loads(data.removeprefix("data: "))) for name, data in events]


def test_stream_sends_text_then_full_response(monkeypatch):
    def ask(question, thread_id=None, *, on_event=None):
        on_event("step", {"label": "đọc văn bản", "detail": "905/QĐ-ĐHBK"})
        on_event("delta", {"text": "Dòng 1\n\n"})
        on_event("reset", {})
        return ChatResponse(thread_id=thread_id, turn_id="x", kind="answer", answer="Dòng 1\n\nđậm", elapsed_ms=1,
                            llm_calls=1)

    response, events = _read_stream(monkeypatch, ask)
    assert response.headers["content-type"].startswith("text/event-stream")
    assert events[:3] == [("step", {"label": "đọc văn bản", "detail": "905/QĐ-ĐHBK"}),
                          ("delta", {"text": "Dòng 1\n\n"}), ("reset", {})]
    assert events[3][0] == "done" and events[3][1]["answer"] == "Dòng 1\n\nđậm" and events[3][1]["thread_id"] == "t1"


def test_stream_hides_error_details(monkeypatch):
    def ask(*args, **kwargs):
        raise RuntimeError("bí mật")

    response, events = _read_stream(monkeypatch, ask)
    assert [name for name, _ in events] == ["error"] and "bí mật" not in response.text


def test_stream_rejects_blank_question():
    assert TestClient(app).post("/api/chat/stream", json={"question": "  "}).status_code == 422


def test_graph_edges_point_into_the_node_list(monkeypatch):
    from core.api import graph_view

    nodes = [{"id": "x", "number": "1/QĐ"}, {"id": "y", "number": "2/QĐ"}]
    edges = [{"source": "y", "target": "x", "type": "REPLACES"}, {"source": "y", "target": "?", "type": "AMENDS"}]
    results = iter([nodes, edges])
    monkeypatch.setattr(graph_view, "run_in_session", lambda *a, **k: SimpleNamespace(rows=next(results)))
    connection = SimpleNamespace(session=lambda read_only: contextlib.nullcontext())
    data = graph_view.load(connection, timeout_seconds=1)
    assert data == {"nodes": [{"number": "1/QĐ"}, {"number": "2/QĐ"}], "edges": [[1, 0, "REPLACES"]]}


def test_graph_endpoint_hides_error_details(monkeypatch):
    def boom():
        raise RuntimeError("bolt://bi-mat")

    monkeypatch.setattr(container, "load_graph_view", boom)
    response = TestClient(app).get("/api/graph")
    assert response.status_code == 500 and "bi-mat" not in response.text
