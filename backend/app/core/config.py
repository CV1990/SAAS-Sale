from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    ENVIRONMENT: str = "local"
    DEBUG: bool = True
    SECRET_KEY: str = "changeme"
    APP_NAME: str = "SaaS ERP"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = "postgresql+asyncpg://saas:saaspassword@localhost:5432/saasdb"
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    JWT_SECRET_KEY: str = "jwt-secret-changeme"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    SAP_HOST: str = ""
    SAP_CLIENT: str = "100"
    SAP_USER: str = ""
    SAP_PASSWORD: str = ""
    SAP_SYSTEM_ID: str = ""
    SAP_USE_REST_API: bool = True
    SAP_BASE_URL: str = ""
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_S3_BUCKET: str = ""
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:80", "http://localhost"]
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
