"""backend/config.py — Centralised settings loaded from .env"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM
    llm_provider: str = "gemini"          # "gemini" | "mistral" | "ollama"
    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"
    mistral_api_key: str = ""
    mistral_model: str = "mistral-small-latest"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # Embeddings
    embedding_model: str = "all-MiniLM-L6-v2"

    # ChromaDB
    chroma_path: str = "./data/chroma"

    # PostgreSQL
    database_url: str = "postgresql://postgres:password@localhost:5432/rag_teaching"

    # Whisper
    whisper_model: str = "base"

    # RAG
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k: int = 5

    # Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_base_url: str = "http://localhost:8000"


settings = Settings()
