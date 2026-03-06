from collections.abc import AsyncIterator

from fastapi.testclient import TestClient

from app.main import app, get_rag


class DummyChunk:
    def __init__(self) -> None:
        self.id = "doc-1:0"
        self.text = "Test chunk"
        self.source = "doc-1.txt"
        self.chunk_index = 0
        self.score = 0.01


class DummyRag:
    settings = type("S", (), {"retrieval_k": 2})()

    async def stream(self, query: str, k: int | None = None) -> tuple[list[DummyChunk], AsyncIterator[str]]:
        async def token_stream() -> AsyncIterator[str]:
            yield "hello "
            yield "world"

        return [DummyChunk()], token_stream()


def override_rag() -> DummyRag:
    return DummyRag()


def test_query_websocket_stream() -> None:
    app.dependency_overrides[get_rag] = override_rag

    with TestClient(app) as client:
        with client.websocket_connect("/query") as websocket:
            websocket.send_text('{"query":"test"}')
            message_types = []
            for _ in range(6):
                message = websocket.receive_json()
                message_types.append(message["type"])
                if message["type"] == "done":
                    break

    app.dependency_overrides.clear()

    assert "citation" in message_types
    assert "token" in message_types
    assert "done" in message_types
