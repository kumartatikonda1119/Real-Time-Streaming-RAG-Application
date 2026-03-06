import json
import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.queue import QueueClient
from app.rag import RAGService


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    app.state.queue = QueueClient(settings)
    app.state.rag = RAGService(settings)
    yield
    await app.state.queue.close()


app = FastAPI(title="Real-Time Streaming RAG", lifespan=lifespan)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_queue() -> QueueClient:
    return app.state.queue


def get_rag() -> RAGService:
    return app.state.rag


@app.get("/health")
async def health(queue: QueueClient = Depends(get_queue)) -> dict[str, Any]:
    return {
        "status": "ok",
        "redis": await queue.ping(),
        "pid": os.getpid(),
    }


@app.post("/ingest")
async def ingest_document(
    file: UploadFile = File(...),
    queue: QueueClient = Depends(get_queue),
    app_settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    doc_id = str(uuid.uuid4())
    filename = f"{doc_id}_{file.filename}"
    destination = Path(app_settings.upload_dir) / filename

    content = await file.read()
    destination.write_bytes(content)

    task_payload = {
        "document_id": doc_id,
        "source": file.filename,
        "file_path": str(destination),
        "submitted_at": time.time(),
        "attempt": 0,
    }

    message_id = await queue.publish_ingest(task_payload)

    return {
        "message": "Document ingestion initiated",
        "document_id": doc_id,
        "message_id": message_id,
    }


@app.websocket("/query")
async def query_socket(websocket: WebSocket, rag: RAGService = Depends(get_rag)) -> None:
    await websocket.accept()
    try:
        while True:
            raw = await websocket.receive_text()
            payload = json.loads(raw)
            query = (payload.get("query") or "").strip()
            top_k = int(payload.get("top_k") or rag.settings.retrieval_k)

            if not query:
                await websocket.send_json({"type": "error", "payload": "Query is required"})
                continue

            stream_start = time.perf_counter()
            await websocket.send_json({"type": "status", "payload": "retrieving"})

            chunks, token_stream = await rag.stream(query=query, k=top_k)

            for index, chunk in enumerate(chunks):
                await websocket.send_json(
                    {
                        "type": "citation",
                        "payload": {
                            "id": chunk.id,
                            "rank": index + 1,
                            "source": chunk.source,
                            "chunk_index": chunk.chunk_index,
                            "score": chunk.score,
                            "preview": chunk.text[:200],
                        },
                    }
                )

            first_token_sent = False
            async for token in token_stream:
                if not first_token_sent:
                    ttft_ms = (time.perf_counter() - stream_start) * 1000
                    await websocket.send_json({"type": "metric", "payload": {"ttft_ms": round(ttft_ms, 2)}})
                    first_token_sent = True
                await websocket.send_json({"type": "token", "payload": token})

            await websocket.send_json({"type": "done", "payload": {"citations": len(chunks)}})
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await websocket.send_json({"type": "error", "payload": str(exc)})
        await websocket.close()
