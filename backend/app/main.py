import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request as StarletteRequest

from app.api.routes import health, voice, documents, gmail, calendar, notion, slack
from app.config.settings import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Garvis API")

# CORS — allow configured frontend + localhost + any Vercel preview URL
_CORS_ORIGINS = list({
    settings.FRONTEND_URL,
    "http://localhost:3000",
    "http://127.0.0.1:3000",
})

app.add_middleware(
    CORSMiddleware,
    allow_origins=_CORS_ORIGINS,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?|https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: StarletteRequest, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "microphone=(self), camera=()"
        return response

app.add_middleware(SecurityHeadersMiddleware)

# Routers
app.include_router(voice.router)                   # POST /api/voice
app.include_router(health.router, prefix="/api")   # GET /api/health
app.include_router(documents.router)               # POST /api/documents/upload
app.include_router(gmail.router)                   # GET /api/gmail/auth, /callback, /status, DELETE /disconnect
app.include_router(calendar.router)               # GET /api/calendar/*
app.include_router(notion.router)                 # GET /api/notion/*
app.include_router(slack.router)                  # GET /api/slack/*


@app.on_event("startup")
async def on_startup():
    logger.info("Garvis API started — voice endpoint at POST http://localhost:8000/api/voice")
