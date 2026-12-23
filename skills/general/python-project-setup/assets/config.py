"""Settings of the application, read once at startup."""

from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Values that change between environments.

    A missing or invalid value stops the application at startup.
    """

    model_config = SettingsConfigDict(
        env_prefix="SHOP_",
        env_file=".env",  # Development only: production sets real variables
        env_ignore_empty=True,  # `KEY=` counts as missing, not as a valid value
        hide_input_in_errors=True,  # Otherwise the error prints the other secrets
        extra="ignore",  # Other tools also keep variables in .env
        frozen=True,
    )

    environment: Literal["development", "test", "production"]
    database_url: SecretStr
    port: int = 8000
