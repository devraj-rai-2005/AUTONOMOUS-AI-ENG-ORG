from functools import lru_cache
from typing import List, Optional
from pydantic import PostgresDsn, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = False

    SECRET_KEY: str = "change-this-in-production-super-secret-key"
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000"]

    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "ai_eng_org"
    POSTGRES_POOL_SIZE: int = 20
    POSTGRES_MAX_OVERFLOW: int = 10

    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM Provider Keys
    GOOGLE_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    # GitHub Access Token (supports both GITHUB_ACCESS_TOKEN and GITHUB_TOKEN)
    GITHUB_ACCESS_TOKEN: Optional[str] = None
    GITHUB_TOKEN: Optional[str] = None

    # Sandbox Configurations
    SANDBOX_DOCKER_HOST: str = "unix://var/run/docker.sock"
    SANDBOX_IMAGE_PYTHON: str = "ai-eng-sandbox:3.10"
    SANDBOX_IMAGE_NODE: str = "node:20-slim"
    SANDBOX_TIMEOUT_SECONDS: int = 300
    SANDBOX_MEM_LIMIT: str = "2g"
    SANDBOX_CPU_QUOTA: int = 200000  # 2 CPUs
    WORKSPACE_BASE_PATH: str = "/tmp/ai_eng_workspaces"

    # Observability
    LANGFUSE_PUBLIC_KEY: Optional[str] = None
    LANGFUSE_SECRET_KEY: Optional[str] = None

    @property
    def EFFECTIVE_GITHUB_TOKEN(self) -> Optional[str]:
        """Returns whichever GitHub token is present."""
        return self.GITHUB_TOKEN or self.GITHUB_ACCESS_TOKEN

    @computed_field
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        return str(
            PostgresDsn.build(
                scheme="postgresql+asyncpg",
                username=self.POSTGRES_USER,
                password=self.POSTGRES_PASSWORD,
                host=self.POSTGRES_SERVER,
                port=self.POSTGRES_PORT,
                path=self.POSTGRES_DB,
            )
        )

    @computed_field
    @property
    def ASYNC_CHECKPOINTER_URI(self) -> str:
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"


@lru_cache()
def get_settings() -> Settings:
    return Settings()