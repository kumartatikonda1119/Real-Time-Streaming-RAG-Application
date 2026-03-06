import asyncio
from collections.abc import AsyncIterator

from app.config import Settings
from app.llm import LLMService
from app.vector_store import RetrievedChunk, VectorStore


class RAGService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.vector_store = VectorStore(settings)
        self.llm = LLMService(settings)

    async def retrieve(self, query: str, k: int | None = None) -> list[RetrievedChunk]:
        top_k = k or self.settings.retrieval_k
        return await asyncio.to_thread(self.vector_store.query, query, top_k)

    async def stream(self, query: str, k: int | None = None) -> tuple[list[RetrievedChunk], AsyncIterator[str]]:
        chunks = await self.retrieve(query=query, k=k)
        return chunks, self.llm.stream_answer(query=query, chunks=chunks)
