from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    DATABASE_URL: str = (
        "postgresql+asyncpg://wallet_user:wallet_pass@localhost:5432/wallet_db"
    )

    APP_NAME: str = "Wallet Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    class Config:
        env_file = ".env"


# Instantiate a single global settings object
settings = Settings()
