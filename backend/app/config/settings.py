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
    SUPABASE_JWT_SECRET: Optional[str] = None
    UPSTASH_REDIS_URL: Optional[str] = None
    UPSTASH_REDIS_TOKEN: Optional[str] = None
    POLYGON_API_KEY: Optional[str] = None
    ELEVENLABS_API_KEY: Optional[str] = None

    # Gmail OAuth
    GMAIL_CLIENT_ID: Optional[str] = None
    GMAIL_CLIENT_SECRET: Optional[str] = None
    GMAIL_REDIRECT_URI: Optional[str] = None      # e.g. http://localhost:8000/api/gmail/callback
    GMAIL_STATE_SECRET: Optional[str] = None      # HMAC key for OAuth state param
    FRONTEND_URL: str = "http://localhost:3000"

    # Google Calendar OAuth (shares Google client with Gmail, different scopes)
    CALENDAR_REDIRECT_URI: Optional[str] = None   # e.g. http://localhost:8000/api/calendar/callback

    # Notion OAuth
    NOTION_CLIENT_ID: Optional[str] = None
    NOTION_CLIENT_SECRET: Optional[str] = None
    NOTION_REDIRECT_URI: Optional[str] = None     # e.g. http://localhost:8000/api/notion/callback

    # Slack OAuth
    SLACK_CLIENT_ID: Optional[str] = None
    SLACK_CLIENT_SECRET: Optional[str] = None
    SLACK_REDIRECT_URI: Optional[str] = None      # e.g. http://localhost:8000/api/slack/callback
    SLACK_SIGNING_SECRET: Optional[str] = None

    # Global daily rate limits (all users combined). Set to 0 to disable.
    GLOBAL_DAILY_CALL_LIMIT: int = 200  # Gemini + TTS calls per day total

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
