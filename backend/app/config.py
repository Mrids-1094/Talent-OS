from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    environment: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "postgresql+asyncpg://talentos:talentos_secret@localhost:5432/talentos_db"
    database_sync_url: str = "postgresql://talentos:talentos_secret@localhost:5432/talentos_db"
    checkpointer_dsn: str = "postgresql://talentos:talentos_secret@localhost:5432/talentos_db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # LLM keys
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # JWT
    jwt_secret: str = "dev_secret_change_in_prod"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # LangSmith
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "talent-os"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
