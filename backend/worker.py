import asyncio
import json
import logging
from pathlib import Path

import redis.asyncio as redis

from app.config import get_settings
from app.ingest import chunk_text, read_document
from app.vector_store import VectorStore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ingestion-worker")


async def ensure_consumer_group(client: redis.Redis, stream_key: str, group_name: str) -> None:
    try:
        await client.xgroup_create(name=stream_key, groupname=group_name, id="0", mkstream=True)
    except redis.ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise


async def process_payload(payload: dict, store: VectorStore) -> None:
    text = await asyncio.to_thread(read_document, payload["file_path"])
    chunks = chunk_text(
        text=text,
        chunk_size=get_settings().chunk_size,
        overlap=get_settings().chunk_overlap,
    )
    if not chunks:
        logger.warning("No text extracted for %s", payload["source"])
        return

    ids = [f"{payload['document_id']}:{idx}" for idx in range(len(chunks))]
    metadatas = [
        {
            "source": payload["source"],
            "document_id": payload["document_id"],
            "chunk_index": idx,
        }
        for idx in range(len(chunks))
    ]

    await asyncio.to_thread(store.upsert_chunks, ids, chunks, metadatas)


async def worker_loop() -> None:
    settings = get_settings()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.vector_db_path).mkdir(parents=True, exist_ok=True)

    store = VectorStore(settings)
    client = redis.Redis(host=settings.redis_host, port=settings.redis_port, decode_responses=True)

    await ensure_consumer_group(client, settings.redis_stream_key, settings.redis_consumer_group)
    logger.info("Worker started: %s", settings.redis_consumer_name)

    while True:
        records = await client.xreadgroup(
            groupname=settings.redis_consumer_group,
            consumername=settings.redis_consumer_name,
            streams={settings.redis_stream_key: ">"},
            count=1,
            block=5000,
        )
        if not records:
            continue

        _, messages = records[0]
        for message_id, fields in messages:
            payload = json.loads(fields["payload"])
            attempts = int(payload.get("attempt", 0))
            try:
                await process_payload(payload, store)
                await client.xack(settings.redis_stream_key, settings.redis_consumer_group, message_id)
                logger.info("Indexed %s", payload.get("source"))
            except Exception as exc:
                logger.exception("Failed processing %s", payload.get("source"))
                if attempts >= 3:
                    await client.xadd(
                        "ingestion_dead_letter",
                        {
                            "payload": json.dumps(payload),
                            "error": str(exc),
                        },
                    )
                    await client.xack(settings.redis_stream_key, settings.redis_consumer_group, message_id)
                else:
                    payload["attempt"] = attempts + 1
                    await client.xadd(settings.redis_stream_key, {"payload": json.dumps(payload)})
                    await client.xack(settings.redis_stream_key, settings.redis_consumer_group, message_id)


if __name__ == "__main__":
    asyncio.run(worker_loop())
