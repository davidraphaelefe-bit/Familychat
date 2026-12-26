from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]  # backend/
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Familychat API"
    env: str = "development"
    debug: bool = True
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"

    jwt_secret: str = Field(default="change-me-in-env", min_length=16)
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days
    cookie_name: str = "familychat_access"
    cookie_secure: bool = False
    cookie_samesite: str = "lax"  # lax | strict | none
    cookie_domain: str | None = None

    # Default DB lives in backend/app.db regardless of CWD
    database_url: str = f"sqlite+aiosqlite:///{(BASE_DIR / 'app.db').as_posix()}"

    # Astra/DataStax Data API (used when both values are present in .env)
    astral_database_url: str | None = None
    astral_database_token: str | None = None
    astra_keyspace: str = "default_keyspace"

    @property
    def astra_enabled(self) -> bool:
        return bool(self.astral_database_url and self.astral_database_token)

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
