from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from the environment and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    db_conn_string: str
    raven_fhir_server: str
    raven_fhir_server_basic_auth: str
    domain: str
    api_audience: str
    issuer: str
    algorithms: list[str]
    minio_endpoint: str
    minio_user: str
    minio_secret: str
    minio_bucket: str

@lru_cache()
def get_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]
