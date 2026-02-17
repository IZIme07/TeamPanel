from pydantic_settings import BaseSettings
from typing import Optional, List
import os
import json


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Security
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = "sqlite:///./teampanel.db"

    # Application
    ENVIRONMENT: str = "development"
    PROJECT_NAME: str = "TeamPanel"
    VERSION: str = "0.1.0"

    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    # API Settings
    API_PREFIX: str = "/api"

    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def cors_origins_parsed(self) -> List[str]:
        """Parse CORS origins from string if needed."""
        if isinstance(self.CORS_ORIGINS, str):
            try:
                return json.loads(self.CORS_ORIGINS)
            except:
                return [self.CORS_ORIGINS]
        return self.CORS_ORIGINS


settings = Settings()
