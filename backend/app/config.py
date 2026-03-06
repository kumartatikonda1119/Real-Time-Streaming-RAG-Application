from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Streaming RAG"
    env: str = "development"
    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:5173"

    redis_host: str = "redis"
    redis_port: int = 6379
    redis_stream_key: str = "ingestion_stream"
    redis_consumer_group: str = "ingestion_workers"
    redis_consumer_name: str = "worker-1"

    vector_db_path: str = "/app/data/chroma"
    vector_collection: str = "documents"
    embedding_dim: int = 384

    upload_dir: str = "/app/data/uploads"
    chunk_size: int = 700
    chunk_overlap: int = 140
    retrieval_k: int = 4

    llm_provider: str = "mock"
    openai_api_key: str | None = Field(default=None)
    openai_model: str = "gpt-4o-mini"


@lru_cache
def get_settings() -> Settings:
    return Settings()
