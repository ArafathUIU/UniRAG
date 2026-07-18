from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    openai_api_key: str = ""
    cohere_api_key: str = ""
    database_url: str = "postgresql+asyncpg://unirag:unirag@localhost:5432/unirag"
    redis_url: str = "redis://localhost:6379"
    minio_access_key: str = "unirag"
    minio_secret_key: str = "unirag_secret"
    minio_endpoint: str = "localhost:9000"
    chroma_persist_dir: str = "chroma_data"
    app_env: str = "development"
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
