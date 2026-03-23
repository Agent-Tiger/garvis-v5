"""Notion OAuth flow endpoints.

GET    /api/notion/auth        → returns Notion OAuth consent URL
GET    /api/notion/callback    → handles OAuth code exchange, stores tokens
GET    /api/notion/status      → returns { connected: bool }
DELETE /api/notion/disconnect  → removes stored tokens
"""

import base64
import logging
from urllib.parse import urlencode, quote as url_quote

import httpx
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Query
from fastapi.responses import JSONResponse, RedirectResponse

from app.config.settings import settings
from app.services.oauth_helpers import sign_state, verify_state
from app.services.oauth_token_manager import get_token_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/notion", tags=["notion"])

_NOTION_AUTH_URL = "https://api.notion.com/v1/oauth/authorize"
_TOKEN_URL = "https://api.notion.com/v1/oauth/token"


# ── Background token exchange ──────────────────────────────────────────────────

async def _exchange_and_store(code: str, user_id: str, credentials: str) -> None:
    """Exchange auth code for token and store — runs after redirect fires."""
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            token_res = await client.post(
                _TOKEN_URL,
                headers={
                    "Authorization": f"Basic {credentials}",
                    "Content-Type": "application/json",
                },
                json={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": settings.NOTION_REDIRECT_URI,
                },
            )
        if token_res.status_code != 200:
            logger.error("notion: bg token exchange failed — %s", token_res.text)
            return
        access_token = token_res.json().get("access_token", "")
        token_mgr = get_token_manager(settings)
        await token_mgr.store_tokens(
            user_id=user_id,
            provider="notion",
            access_token=access_token,
            refresh_token=None,
            expires_in=365 * 24 * 3600,
        )
        logger.info("notion: bg token stored for user_id=%s", user_id)
    except Exception as exc:
        logger.error("notion: bg token exchange error — %s", exc)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/auth")
async def notion_auth(x_user_id: str = Header(..., alias="x-user-id")):
    """Return Notion OAuth consent URL for the user."""
    if not settings.NOTION_CLIENT_ID or not settings.NOTION_REDIRECT_URI:
        raise HTTPException(500, "Notion OAuth not configured")

    state = sign_state(x_user_id)
    params = {
        "client_id": settings.NOTION_CLIENT_ID,
        "redirect_uri": settings.NOTION_REDIRECT_URI,
        "response_type": "code",
        "owner": "user",
        "state": state,
    }
    auth_url = f"{_NOTION_AUTH_URL}?{urlencode(params)}"
    return JSONResponse({"auth_url": auth_url})


@router.get("/callback")
async def notion_callback(
    background_tasks: BackgroundTasks,
    code: str = Query(None),
    state: str = Query(None),
    error: str | None = Query(None),
):
    """Handle Notion OAuth callback — redirect immediately, exchange token in background."""
    frontend_url = settings.FRONTEND_URL or "http://localhost:3000"

    if error or not code or not state:
        reason = error or "missing_params"
        return RedirectResponse(f"{frontend_url}/settings?notion=error&reason={url_quote(str(reason))}")

    try:
        user_id = verify_state(state)
    except HTTPException:
        return RedirectResponse(f"{frontend_url}/settings?notion=error&reason=csrf")

    if not settings.NOTION_CLIENT_ID or not settings.NOTION_CLIENT_SECRET or not settings.NOTION_REDIRECT_URI:
        return RedirectResponse(f"{frontend_url}/settings?notion=error&reason=not_configured")

    credentials = base64.b64encode(
        f"{settings.NOTION_CLIENT_ID}:{settings.NOTION_CLIENT_SECRET}".encode()
    ).decode()

    # Queue exchange + store — response fires immediately so OAuth provider doesn't timeout
    background_tasks.add_task(_exchange_and_store, code, user_id, credentials)
    logger.info("notion/callback: queued bg exchange for user_id=%s", user_id)
    return RedirectResponse(f"{frontend_url}/settings?notion=connected")


@router.get("/status")
async def notion_status(x_user_id: str = Header(..., alias="x-user-id")):
    """Check whether the user has connected Notion."""
    token_mgr = get_token_manager(settings)
    row = await token_mgr.get_token_row(x_user_id, "notion")
    return JSONResponse({"connected": row is not None})


@router.delete("/disconnect")
async def notion_disconnect(x_user_id: str = Header(..., alias="x-user-id")):
    """Disconnect Notion — delete stored tokens."""
    token_mgr = get_token_manager(settings)
    await token_mgr.delete_tokens(x_user_id, "notion")
    return JSONResponse({"disconnected": True})
