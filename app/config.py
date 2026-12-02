from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    tap_secret_key: str = ""
    tap_api_base: str = "https://api.tap.company/v2"
    tap_destination_id: str = ""
    strict_destinations: bool = False

    host: str = "0.0.0.0"
    port: int = 8090
    public_base_url: str = ""
    database_path: str = "data/souqna.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()
