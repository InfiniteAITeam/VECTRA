import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Centralized application settings loaded from environment variables."""

    # --- Application ---
    APP_NAME: str = "VECTRA Migration Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # --- Databricks / MLflow ---
    DATABRICKS_HOST: str = ""
    DATABRICKS_TOKEN: str = ""

    # --- GCP / Vertex AI ---
    GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = None
    GCP_PROJECT: str = ""
    GCP_REGION: str = "us-central1"
    GCS_BUCKET: str = ""

    # --- Database ---
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/migration_db"

    # --- Celery / Redis ---
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    # --- CORS ---
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
