from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    app_name: str = "Enterprise Knowledge Base"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/knowledge_base"

    # JWT
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24 hours

    # File storage
    upload_dir: str = "./uploads"

    # LLM (MiMo API, OpenAI-compatible)
    llm_api_key: str = ""
    llm_base_url: str = "https://token-plan-sgp.xiaomimimo.com/v1"
    llm_model: str = "mimo-v2.5-pro"

    # Embedding
    embedding_model_name: str = "BAAI/bge-m3"
    embedding_dimension: int = 1024

    # RAG
    chunk_size: int = 800
    chunk_overlap: int = 150
    top_k: int = 5
    relevance_threshold: float = 0.3

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
