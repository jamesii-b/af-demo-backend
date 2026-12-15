import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    jwt_secret: str
    jwt_algorithm: str
    jwt_expire_minutes: int
    database_path: str
    cors_origins: list[str]


@lru_cache
def get_settings() -> Settings:
    secret = os.environ.get("JWT_SECRET", "")
    if not secret:
        raise RuntimeError("JWT_SECRET environment variable is required")
    origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173")
    return Settings(
        jwt_secret=secret,
        jwt_algorithm="HS256",
        jwt_expire_minutes=int(os.environ.get("JWT_EXPIRE_MINUTES", "60")),
        database_path=os.environ.get("DATABASE_PATH", "notes.db"),
        cors_origins=[o.strip() for o in origins.split(",") if o.strip()],
    )
