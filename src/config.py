import os
from pathlib import Path

import yaml
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    discord_webhook_url: str = ""
    database_url: str = "sqlite:///data/jobs.db"
    scan_interval_minutes: int = 15
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


def load_companies(config_path: str = "config/companies.yaml") -> list[dict]:
    """Load company configurations from YAML file."""
    path = Path(config_path)
    if not path.exists():
        return []

    with open(path) as f:
        data = yaml.safe_load(f) or {}

    return data.get("companies", [])


settings = Settings()
