"""
Application Settings Manager.
Loads and validates settings from environment variables using Pydantic.
"""
import os
try:
    from pydantic_settings import BaseSettings
except ImportError:
    # Fallback to older pydantic if pydantic-settings implies older version
    from pydantic import BaseSettings

class Settings(BaseSettings):
    """Configuration settings loaded from .env and environment variables."""
    # LLM Settings
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    default_model: str = os.getenv("DEFAULT_MODEL", "llama3")
    
    # Vector DB
    chroma_persist_dir: str = os.getenv("CHROMA_PERSIST_DIR", "vector_db/chroma")
    
    # App
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    debug: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    class Config:
        env_file = ".env"

# Global settings instance
settings = Settings()
