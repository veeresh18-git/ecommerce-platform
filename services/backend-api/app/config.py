from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from environment variables first, then from a local .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    product_service_url: str = "http://127.0.0.1:8001"
    order_service_url: str = "http://127.0.0.1:8002"
    # Web pages from these addresses may call the API. Separate with commas.
    allowed_origins: str = "http://localhost:3000"
    timeout_seconds: float = 3
    log_level: str = "INFO"


settings = Settings()
