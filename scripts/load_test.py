import asyncio
import json
import statistics
import time

import websockets


WS_URL = "ws://localhost:8000/query"
CLIENTS = 10
REQUESTS_PER_CLIENT = 5


async def single_request() -> tuple[float, float]:
    start = time.perf_counter()
    ttft = None
    async with websockets.connect(WS_URL) as socket:
        await socket.send(json.dumps({"query": "Summarize indexed content", "top_k": 4}))
        while True:
            message = json.loads(await socket.recv())
            if message["type"] == "metric" and ttft is None:
                ttft = message["payload"]["ttft_ms"]
            if message["type"] in {"done", "error"}:
                break

    latency = (time.perf_counter() - start) * 1000
    return (ttft or latency), latency


async def client_routine() -> list[tuple[float, float]]:
    results: list[tuple[float, float]] = []
    for _ in range(REQUESTS_PER_CLIENT):
        results.append(await single_request())
    return results


async def main() -> None:
    all_results = await asyncio.gather(*[client_routine() for _ in range(CLIENTS)])
    flat = [item for group in all_results for item in group]

    ttfts = [x[0] for x in flat]
    latencies = [x[1] for x in flat]

    print(f"Total requests: {len(flat)}")
    print(f"TTFT p50: {statistics.median(ttfts):.2f} ms")
    print(f"TTFT p95: {statistics.quantiles(ttfts, n=20)[18]:.2f} ms")
    print(f"Latency p50: {statistics.median(latencies):.2f} ms")
    print(f"Latency p95: {statistics.quantiles(latencies, n=20)[18]:.2f} ms")


if __name__ == "__main__":
    asyncio.run(main())
