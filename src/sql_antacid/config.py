"""Application settings, read from environment variables and an optional .env file."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM (Gemini)
    gemini_api_key: str = ""
    gemini_model: str = ""

    # SLMs
    bam_model: str = "martvalentino/tasi113-bam"
    sam_model: str = "martvalentino/tasi113-sam"
    lom_model: str = "martvalentino/tasi113-lom"
    slm_device: str = "cuda:0"
    slm_max_new_tokens: int = 800

    # RAG
    rag_enabled: bool = False
    embed_model: str = "Qwen/Qwen3-Embedding-0.6B"
    vector_db_path: str = "knowledge_base/tasi113_knowledge_base"
    vector_collection: str = "text2sql_knowledge_base"
    rag_top_k: int = 1

    # Misc
    sql_dialect: str = "sqlite"
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
