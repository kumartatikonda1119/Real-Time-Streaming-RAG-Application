from collections.abc import Sequence
from dataclasses import dataclass
import time

import chromadb

from app.config import Settings
from app.embeddings import embed_many, embed_text


@dataclass
class RetrievedChunk:
    id: str
    text: str
    source: str
    chunk_index: int
    score: float


class VectorStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        retries = 8
        last_error: Exception | None = None

        for attempt in range(retries):
            try:
                client = chromadb.PersistentClient(path=settings.vector_db_path)
                self.collection = client.get_or_create_collection(name=settings.vector_collection)
                return
            except Exception as exc:
                last_error = exc
                if attempt == retries - 1:
                    break
                time.sleep(0.4 * (attempt + 1))

        if last_error:
            raise last_error

    def upsert_chunks(
        self,
        ids: Sequence[str],
        texts: Sequence[str],
        metadatas: Sequence[dict],
    ) -> None:
        embeddings = embed_many(list(texts), dim=self.settings.embedding_dim)
        self.collection.upsert(
            ids=list(ids),
            documents=list(texts),
            metadatas=list(metadatas),
            embeddings=embeddings,
        )

    def query(self, query: str, k: int) -> list[RetrievedChunk]:
        query_embedding = embed_text(query, dim=self.settings.embedding_dim)
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            include=["documents", "metadatas", "distances"],
        )

        ids = result.get("ids", [[]])[0]
        docs = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        chunks: list[RetrievedChunk] = []
        for idx, chunk_id in enumerate(ids):
            metadata = metadatas[idx] if idx < len(metadatas) and metadatas[idx] else {}
            chunks.append(
                RetrievedChunk(
                    id=chunk_id,
                    text=docs[idx],
                    source=str(metadata.get("source", "unknown")),
                    chunk_index=int(metadata.get("chunk_index", 0)),
                    score=float(distances[idx]) if idx < len(distances) else 0.0,
                )
            )

        return chunks
