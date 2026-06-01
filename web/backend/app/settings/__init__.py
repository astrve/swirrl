from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SWIRRL_",
        env_file=".env",
        extra="ignore",
    )

    DEBUG: bool = True
    DATABASE_URL: str = "sqlite+aiosqlite:///./swirrl.db"
    SECRET_KEY: str = "dev-secret-change-in-production"
    COOKIE_SECURE: bool = False
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]
    SETUP_TOKEN: str | None = None


settings = Settings()
