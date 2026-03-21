"""Google Calendar OAuth flow endpoints.

GET    /api/calendar/auth        → returns Google OAuth consent URL
GET    /api/calendar/callback    → handles OAuth code exchange, stores tokens
GET    /api/calendar/status      → returns { connected: bool }
DELETE /api/calendar/disconnect  → removes stored tokens
"""

import hashlib
import hmac
import logging
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import JSONResponse, RedirectResponse

from app.config.settings import settings
from app.services.oauth_token_manager import get_token_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/calendar", tags=["calendar"])

_GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN_URL = "https://oauth2.googleapis.com/token"
_REVOKE_URL = "https://oauth2.googleapis.com/revoke"
_SCOPES = (
    "https://www.googleapis.com/auth/calendar.readonly "
    "https://www.googleapis.com/auth/calendar.events"
)


# ── CSRF state helpers ────────────────────────────────────────────────────────

def _sign_state(user_id: str) -> str:
    """Return HMAC-signed state param: user_id|signature"""
    secret = (settings.GMAIL_STATE_SECRET or "dev-secret").encode()
    sig = hmac.new(secret, user_id.encode(), hashlib.sha256).hexdigest()
    return f"{user_id}|{sig}"


def _verify_state(state: str) -> str:
    """Verify state param and return user_id, or raise on tamper."""
    try:
        user_id, sig = state.split("|", 1)
    except ValueError:
        raise HTTPException(400, "Invalid state param")
    expected = _sign_state(user_id)
    if not hmac.compare_digest(state, expected):
        raise HTTPException(400, "State signature mismatch — possible CSRF")
    return user_id


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/auth")
async def calendar_auth(x_user_id: str = Header(..., alias="x-user-id")):
    """Return Google OAuth consent URL for the user."""
    if not settings.GMAIL_CLIENT_ID or not settings.CALENDAR_REDIRECT_URI:
        raise HTTPException(500, "Calendar OAuth not configured")

    state = _sign_state(x_user_id)
    params = {
        "client_id": settings.GMAIL_CLIENT_ID,
        "redirect_uri": settings.CALENDAR_REDIRECT_URI,
        "response_type": "code",
        "scope": _SCOPES,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    auth_url = f"{_GOOGLE_AUTH_URL}?{urlencode(params)}"
    return JSONResponse({"auth_url": auth_url})


@router.get("/callback")
async def calendar_callback(
    code: str = Query(...),
    state: str = Query(...),
    error: str | None = Query(None),
):
    """Handle Google OAuth callback — exchange code for tokens."""
    frontend_url = settings.FRONTEND_URL or "http://localhost:3000"

    if error:
        return RedirectResponse(f"{frontend_url}/settings?calendar=error&reason={error}")

    try:
        user_id = _verify_state(state)
    except HTTPException:
        return RedirectResponse(f"{frontend_url}/settings?calendar=error&reason=csrf")

    logger.info("calendar/callback: storing token for user_id=%s", user_id)

    if (
        not settings.GMAIL_CLIENT_ID
        or not settings.GMAIL_CLIENT_SECRET
        or not settings.CALENDAR_REDIRECT_URI
    ):
        return RedirectResponse(
            f"{frontend_url}/settings?calendar=error&reason=not_configured"
        )

    # Exchange code for tokens
    async with httpx.AsyncClient(timeout=15) as client:
        token_res = await client.post(
            _TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GMAIL_CLIENT_ID,
                "client_secret": settings.GMAIL_CLIENT_SECRET,
                "redirect_uri": settings.CALENDAR_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )

    if token_res.status_code != 200:
        logger.error("calendar callback: token exchange failed — %s", token_res.text)
        return RedirectResponse(
            f"{frontend_url}/settings?calendar=error&reason=token_exchange"
        )

    token_data = token_res.json()
    token_mgr = get_token_manager(settings)
    await token_mgr.store_tokens(
        user_id=user_id,
        provider="calendar",
        access_token=token_data["access_token"],
        refresh_token=token_data.get("refresh_token"),
        expires_in=token_data.get("expires_in", 3600),
    )

    return RedirectResponse(f"{frontend_url}/settings?calendar=connected")


@router.get("/status")
async def calendar_status(x_user_id: str = Header(..., alias="x-user-id")):
    """Check whether the user has connected Google Calendar."""
    logger.info("calendar/status: checking user_id=%s", x_user_id)
    token_mgr = get_token_manager(settings)
    row = await token_mgr.get_token_row(x_user_id, "calendar")
    logger.info("calendar/status: connected=%s", row is not None)
    return JSONResponse({"connected": row is not None})


@router.delete("/disconnect")
async def calendar_disconnect(x_user_id: str = Header(..., alias="x-user-id")):
    """Disconnect Google Calendar — delete stored tokens and revoke with Google."""
    token_mgr = get_token_manager(settings)
    await token_mgr.revoke_and_delete(
        user_id=x_user_id,
        provider="calendar",
        revoke_url=_REVOKE_URL,
    )
    return JSONResponse({"disconnected": True})
