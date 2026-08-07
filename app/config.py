import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_VLM_MODEL: str = "llava-phi3"
    OLLAMA_CODEGEN_MODEL: str = "llava-phi3"
    OLLAMA_NUM_CTX: int = 2048
    MAX_IMAGE_DIM: int = 1024
    DATABASE_PATH: str = "sketch2code.db"
    STORAGE_DIR: str = "storage"
    
    BASE_DIR: Path = Path(__file__).resolve().parent.parent

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

# Ensure storage directory exists
storage_path = settings.BASE_DIR / settings.STORAGE_DIR
storage_path.mkdir(parents=True, exist_ok=True)
(storage_path / "sketches").mkdir(parents=True, exist_ok=True)
(storage_path / "outputs").mkdir(parents=True, exist_ok=True)
