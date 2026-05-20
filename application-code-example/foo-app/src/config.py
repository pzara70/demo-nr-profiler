import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    pokeapi_base_url: str
    bar_app_base_url: str


def get_settings() -> Settings:
    return Settings(
        pokeapi_base_url=os.environ.get(
            "POKEAPI_BASE_URL",
            "https://pokeapi.co/api/v2",
        ),
        bar_app_base_url=os.environ.get(
            "BAR_APP_BASE_URL",
            "http://127.0.0.1:80",
        ),
    )
