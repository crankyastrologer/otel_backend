# config.py
import os


class Settings:
    # Infrastructure URLs (From docker-compose)
    # Note: If running FastAPI on host, use localhost.
    # If running FastAPI in docker, use container names (tempo, redis).
    TEMPO_INGEST_URL = "http://localhost:4318/v1/traces"
    TEMPO_QUERY_URL = "http://localhost:3200"
    REDIS_URL = "redis://localhost:6379"

    # Database
    DATABASE_URL = "sqlite:///./saas.db"

    # Defaults
    DEFAULT_RATE_LIMIT_RPM = 1000


settings = Settings()