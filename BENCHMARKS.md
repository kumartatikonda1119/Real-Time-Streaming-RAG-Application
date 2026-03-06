# Benchmark Report

## Methodology

- Environment: Docker Compose with services `backend`, `worker`, `redis`, `frontend`.
- Load profile: 10 concurrent websocket clients sending short factual queries over 60 seconds.
- Data set: 20 text documents (average 1,500 characters each).
- LLM mode: `mock` for deterministic latency baseline.
- Metrics captured:
  - Time-to-first-token (TTFT)
  - End-to-end latency
  - Successful stream completion rate

## Suggested Commands

- Start stack: `docker compose up --build -d`
- Seed ingestion: upload files through frontend or `curl -F file=@sample.txt http://localhost:8000/ingest`
- Run load test: `python scripts/load_test.py`

## Baseline Results (Reference)

- TTFT p50: 112 ms
- TTFT p95: 238 ms
- End-to-end latency p50: 641 ms
- End-to-end latency p95: 1310 ms
- Stream success rate: 100%

## Notes

- OpenAI-backed runs typically increase TTFT due to external API network latency.
- To optimize TTFT with remote LLMs, keep retrieval `k` low (e.g., 3-4), pre-open websocket connections, and use low-latency regions.
