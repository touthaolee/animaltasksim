"""Application configuration and settings."""
import os
from typing import List
from urllib.parse import quote_plus
from pydantic_settings import BaseSettings
from pydantic import model_validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    MYSQL_HOST: str = "mysql-vibecode"
    MYSQL_PORT: int = 3306
    MYSQL_DATABASE: str = "animaltasksim"
    MYSQL_USER: str = "animaltasksim_user"
    MYSQL_PASSWORD: str
    
    # Redis
    REDIS_HOST: str = "redis-vibecode"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 1
    
    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_SECRET_KEY: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    
    # Celery - constructed from Redis settings
    CELERY_BROKER_URL: str = ""
    CELERY_RESULT_BACKEND: str = ""
    
    # Frontend
    VITE_API_URL: str = "http://localhost:8000"
    VITE_WS_URL: str = "ws://localhost:8000"
    
    # Deployment
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173,https://vibecodesoftware.com"
    
    # File Storage
    RUNS_DIRECTORY: str = "/app/runs"
    MAX_UPLOAD_SIZE: int = 104857600  # 100MB
    
    # Training
    MAX_CONCURRENT_TRAINING: int = 2
    MAX_EPISODES_PER_RUN: int = 100
    DEFAULT_TIMEOUT_MINUTES: int = 60
    
    @model_validator(mode='after')
    def build_redis_urls(self):
        """Build Redis URLs with password if provided."""
        if self.REDIS_PASSWORD:
            encoded_password = quote_plus(self.REDIS_PASSWORD)
            redis_auth = f":{encoded_password}@"
        else:
            redis_auth = ""
        if not self.CELERY_BROKER_URL:
            self.CELERY_BROKER_URL = f"redis://{redis_auth}{self.REDIS_HOST}:{self.REDIS_PORT}/2"
        if not self.CELERY_RESULT_BACKEND:
            self.CELERY_RESULT_BACKEND = f"redis://{redis_auth}{self.REDIS_HOST}:{self.REDIS_PORT}/3"
        return self
    
    @property
    def database_url(self) -> str:
        """Get SQLAlchemy database URL."""
        return f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
    
    @property
    def redis_url(self) -> str:
        """Get Redis URL."""
        if self.REDIS_PASSWORD:
            encoded_password = quote_plus(self.REDIS_PASSWORD)
            return f"redis://:{encoded_password}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Get CORS origins as list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra environment variables


settings = Settings()
