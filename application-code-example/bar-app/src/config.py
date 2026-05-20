import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    foo_app_base_url: str
    redis_url: str
    postgres_url: str


def get_settings() -> Settings:
    return Settings(
        foo_app_base_url=os.environ.get(
            "FOO_APP_BASE_URL",
            "http://127.0.0.1:8000",
        ),
        redis_url=os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0"),
        postgres_url=os.environ.get(
            "POSTGRES_URL",
            "postgresql://postgres:postgres@127.0.0.1:5432/postgres",
        ),
    )
