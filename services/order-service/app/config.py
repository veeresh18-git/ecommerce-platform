from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from environment variables first, then from a local .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # No default: a missing database address must stop the service at startup.
    # SecretStr prints as ********** if somebody logs it by accident.
    database_url: SecretStr
    log_level: str = "INFO"


settings = Settings()
