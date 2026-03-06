# Architecture Diagram

```mermaid
graph TD
    U[User Browser\nReact Frontend] -->|WebSocket /query| A[FastAPI API Server]
    U -->|HTTP POST /ingest| A
    A -->|XADD ingestion task| R[(Redis Stream)]
    W[Background Worker] -->|XREADGROUP| R
    W -->|Chunk + Embed + Upsert| V[(ChromaDB Persisted)]
    A -->|Retrieve top-k chunks| V
    A -->|Token stream + citations| U
```

## Components

- API server: handles WebSocket query streaming and ingestion endpoint.
- Redis stream: decouples request handling from ingestion processing.
- Worker: processes documents asynchronously and indexes chunks.
- ChromaDB: local persisted vector database for retrieval.
- Frontend: renders streaming tokens and citations in real time.
