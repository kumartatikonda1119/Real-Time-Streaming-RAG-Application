# Real-Time Streaming RAG with FastAPI

A full-stack, real-time RAG application that streams answer tokens and citations over WebSocket while ingesting new documents asynchronously through a Redis-backed worker pipeline.

## Features

- WebSocket `/query` endpoint for token-by-token streaming responses.
- Real-time citation events sent during the response stream.
- Async `/ingest` endpoint that publishes document jobs to Redis Stream.
- Background worker that chunks, embeds, and indexes documents in ChromaDB.
- React frontend for live streaming answers, citations, and file uploads.
- Dockerized multi-service deployment with backend, worker, redis, frontend.

## Tech Stack

- Backend: FastAPI (async), Redis, ChromaDB, Python
- Worker: Python asyncio + Redis Streams consumer group
- Frontend: React + Vite
- Infra: Docker Compose

## Quick Start

1. Copy environment file:
   - `cp .env.example .env`
2. Start all services:
   - `docker compose up --build -d`
3. Open frontend:
   - `http://localhost:5173`
4. Health check:
   - `curl http://localhost:8000/health`

## API

- `POST /ingest`
  - multipart `file` (`.txt`, `.pdf`)
  - Returns queue message + document id.
- `GET /health`
  - Service and Redis health metadata.
- `WS /query`
  - Client request: `{"query":"...","top_k":4}`
  - Server message protocol:
    - `{"type":"status","payload":"retrieving"}`
    - `{"type":"citation","payload":{...}}`
    - `{"type":"metric","payload":{"ttft_ms":123.4}}`
    - `{"type":"token","payload":"hello "}`
    - `{"type":"done","payload":{"citations":4}}`
    - `{"type":"error","payload":"..."}`

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Testing

Run backend tests inside container:

- `docker compose exec backend pytest`

## Benchmarking

Reference methodology and baseline in [BENCHMARKS.md](BENCHMARKS.md).

## Notes

- Default `LLM_PROVIDER=mock` for deterministic local runs and low latency.
- Set `LLM_PROVIDER=openai` and `OPENAI_API_KEY` to use OpenAI streaming.
- Indexed content is persisted to `./data/chroma`.
