"""Slack OAuth flow endpoints.

GET    /api/slack/auth        → returns Slack OAuth consent URL
GET    /api/slack/callback    → handles OAuth code exchange, stores tokens
GET    /api/slack/status      → returns { connected: bool }
DELETE /api/slack/disconnect  → removes stored tokens and revokes
"""

import logging
from urllib.parse import urlencode, quote as url_quote

import httpx
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Query
from fastapi.responses import JSONResponse, RedirectResponse

from app.config.settings import settings
from app.services.oauth_helpers import sign_state, verify_state
from app.services.oauth_token_manager import get_token_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/slack", tags=["slack"])

_SLACK_AUTH_URL = "https://slack.com/oauth/v2/authorize"
_TOKEN_URL = "https://slack.com/api/oauth.v2.access"
_REVOKE_URL = "https://slack.com/api/auth.revoke"

# User scopes needed for search + read
_USER_SCOPES = "search:read channels:read channels:history"


# ── Background token exchange ──────────────────────────────────────────────────

async def _exchange_and_store(
    code: str,
    user_id: str,
    client_id: str,
    client_secret: str,
    redirect_uri: str,
) -> None:
    """Exchange auth code for token and store — runs after redirect fires."""
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            token_res = await client.post(
                _TOKEN_URL,
                data={
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": redirect_uri,
                },
            )
        if token_res.status_code != 200:
            logger.error("slack: bg token exchange HTTP error — %s", token_res.text)
            return
        token_data = token_res.json()
        if not token_data.get("ok"):
            logger.error("slack: bg token exchange failed — %s", token_data.get("error"))
            return
        authed_user = token_data.get("authed_user", {})
        access_token = authed_user.get("access_token") or token_data.get("access_token", "")
        token_mgr = get_token_manager(settings)
        await token_mgr.store_tokens(
            user_id=user_id,
            provider="slack",
            access_token=access_token,
            refresh_token=None,
            expires_in=365 * 24 * 3600,
        )
        logger.info("slack: bg token stored for user_id=%s", user_id)
    except Exception as exc:
        logger.error("slack: bg token exchange error — %s", exc)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/auth")
async def slack_auth(x_user_id: str = Header(..., alias="x-user-id")):
    """Return Slack OAuth consent URL for the user."""
    if not settings.SLACK_CLIENT_ID or not settings.SLACK_REDIRECT_URI:
        raise HTTPException(500, "Slack OAuth not configured")

    state = sign_state(x_user_id)
    params = {
        "client_id": settings.SLACK_CLIENT_ID,
        "redirect_uri": settings.SLACK_REDIRECT_URI,
        "user_scope": _USER_SCOPES,
        "state": state,
    }
    auth_url = f"{_SLACK_AUTH_URL}?{urlencode(params)}"
    return JSONResponse({"auth_url": auth_url})


@router.get("/callback")
async def slack_callback(
    background_tasks: BackgroundTasks,
    code: str = Query(None),
    state: str = Query(None),
    error: str | None = Query(None),
):
    """Handle Slack OAuth callback — redirect immediately, exchange token in background."""
    frontend_url = settings.FRONTEND_URL or "http://localhost:3000"

    if error or not code or not state:
        reason = error or "missing_params"
        return RedirectResponse(f"{frontend_url}/settings?slack=error&reason={url_quote(str(reason))}")

    try:
        user_id = verify_state(state)
    except HTTPException:
        return RedirectResponse(f"{frontend_url}/settings?slack=error&reason=csrf")

    if not settings.SLACK_CLIENT_ID or not settings.SLACK_CLIENT_SECRET or not settings.SLACK_REDIRECT_URI:
        return RedirectResponse(f"{frontend_url}/settings?slack=error&reason=not_configured")

    # Queue exchange + store — response fires immediately so OAuth provider doesn't timeout
    background_tasks.add_task(
        _exchange_and_store,
        code,
        user_id,
        settings.SLACK_CLIENT_ID,
        settings.SLACK_CLIENT_SECRET,
        settings.SLACK_REDIRECT_URI,
    )
    logger.info("slack/callback: queued bg exchange for user_id=%s", user_id)
    return RedirectResponse(f"{frontend_url}/settings?slack=connected")


@router.get("/status")
async def slack_status(x_user_id: str = Header(..., alias="x-user-id")):
    """Check whether the user has connected Slack."""
    token_mgr = get_token_manager(settings)
    row = await token_mgr.get_token_row(x_user_id, "slack")
    return JSONResponse({"connected": row is not None})


@router.delete("/disconnect")
async def slack_disconnect(x_user_id: str = Header(..., alias="x-user-id")):
    """Disconnect Slack — revoke token and delete from Supabase."""
    token_mgr = get_token_manager(settings)
    await token_mgr.revoke_and_delete(
        user_id=x_user_id,
        provider="slack",
        revoke_url=_REVOKE_URL,
    )
    return JSONResponse({"disconnected": True})
