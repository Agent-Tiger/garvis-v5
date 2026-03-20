from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Required in Phase 1
    DEEPGRAM_API_KEY: str
    GEMINI_API_KEY: str
    CARTESIA_API_KEY: str

    # Optional — needed in later phases
    TAVILY_API_KEY: Optional[str] = None
    EXA_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    QDRANT_URL: Optional[str] = None
    QDRANT_API_KEY: Optional[str] = None
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    UPSTASH_REDIS_URL: Optional[str] = None
    UPSTASH_REDIS_TOKEN: Optional[str] = None
    STRIPE_SECRET_KEY: Optional[str] = None
    STRIPE_WEBHOOK_SECRET: Optional[str] = None
    POLYGON_API_KEY: Optional[str] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
