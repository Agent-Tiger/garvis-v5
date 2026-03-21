import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health, voice, documents, billing, gmail, calendar, notion, slack

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Garvis API")

# CORS — open for development; tighten for production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(voice.router)                   # POST /api/voice
app.include_router(health.router, prefix="/api")   # GET /api/health
app.include_router(documents.router)               # POST /api/documents/upload
app.include_router(billing.router)                 # POST /api/billing/checkout, GET /api/billing/plans
app.include_router(gmail.router)                   # GET /api/gmail/auth, /callback, /status, DELETE /disconnect
app.include_router(calendar.router)               # GET /api/calendar/*
app.include_router(notion.router)                 # GET /api/notion/*
app.include_router(slack.router)                  # GET /api/slack/*


@app.on_event("startup")
async def on_startup():
    logger.info("Garvis API started — voice endpoint at POST http://localhost:8000/api/voice")
