"""Gmail OAuth flow endpoints.

GET  /api/gmail/auth        → returns Google OAuth consent URL
GET  /api/gmail/callback    → handles OAuth code exchange, stores tokens
GET  /api/gmail/status      → returns { connected: bool }
DELETE /api/gmail/disconnect → removes stored tokens
"""

import hashlib
import hmac
import json
import logging
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import JSONResponse, RedirectResponse

from app.config.settings import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/gmail", tags=["gmail"])

_GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN_URL = "https://oauth2.googleapis.com/token"
_REVOKE_URL = "https://oauth2.googleapis.com/revoke"
_SCOPES = "https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.send"


# ── CSRF state helpers ───────────────────────────────────────────────────────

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


# ── Supabase helpers ─────────────────────────────────────────────────────────

def _sb_headers() -> dict:
    return {
        "apikey": settings.SUPABASE_KEY or "",
        "Authorization": f"Bearer {settings.SUPABASE_KEY or ''}",
        "Content-Type": "application/json",
    }


async def _upsert_tokens(
    user_id: str,
    access_token: str,
    refresh_token: str | None,
    expires_in: int,
) -> None:
    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        logger.warning("gmail callback: Supabase not configured, tokens not stored")
        return

    expires_at = (datetime.now(tz=timezone.utc) + timedelta(seconds=expires_in)).isoformat()
    payload = {
        "user_id": user_id,
        "provider": "gmail",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_at": expires_at,
        "updated_at": datetime.now(tz=timezone.utc).isoformat(),
    }

    async with httpx.AsyncClient(timeout=10) as client:
        res = await client.post(
            f"{settings.SUPABASE_URL}/rest/v1/user_oauth_tokens",
            headers={**_sb_headers(), "Prefer": "resolution=merge-duplicates,return=representation"},
            json=payload,
        )
        logger.info("gmail: upsert tokens status=%s body=%s", res.status_code, res.text[:200])
        if res.status_code not in (200, 201, 204):
            logger.error("gmail: upsert tokens FAILED — status=%s body=%s", res.status_code, res.text)


async def _delete_tokens(user_id: str) -> None:
    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        return
    async with httpx.AsyncClient(timeout=10) as client:
        await client.delete(
            f"{settings.SUPABASE_URL}/rest/v1/user_oauth_tokens",
            headers=_sb_headers(),
            params={"user_id": f"eq.{user_id}", "provider": "eq.gmail"},
        )


async def _get_token_row(user_id: str) -> dict | None:
    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        return None
    async with httpx.AsyncClient(timeout=10) as client:
        res = await client.get(
            f"{settings.SUPABASE_URL}/rest/v1/user_oauth_tokens",
            headers=_sb_headers(),
            params={
                "user_id": f"eq.{user_id}",
                "provider": "eq.gmail",
                "select": "access_token,refresh_token,expires_at",
            },
        )
        rows = res.json() if res.status_code == 200 else []
        return rows[0] if rows else None


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/auth")
async def gmail_auth(x_user_id: str = Header(..., alias="x-user-id")):
    """Return Google OAuth consent URL for the user."""
    if not settings.GMAIL_CLIENT_ID or not settings.GMAIL_REDIRECT_URI:
        raise HTTPException(500, "Gmail OAuth not configured")

    state = _sign_state(x_user_id)
    params = {
        "client_id": settings.GMAIL_CLIENT_ID,
        "redirect_uri": settings.GMAIL_REDIRECT_URI,
        "response_type": "code",
        "scope": _SCOPES,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    auth_url = f"{_GOOGLE_AUTH_URL}?{urlencode(params)}"
    return JSONResponse({"auth_url": auth_url})


@router.get("/callback")
async def gmail_callback(
    code: str = Query(...),
    state: str = Query(...),
    error: str | None = Query(None),
):
    """Handle Google OAuth callback — exchange code for tokens."""
    frontend_url = settings.FRONTEND_URL or "http://localhost:3000"

    if error:
        return RedirectResponse(f"{frontend_url}/settings?gmail=error&reason={error}")

    try:
        user_id = _verify_state(state)
    except HTTPException:
        return RedirectResponse(f"{frontend_url}/settings?gmail=error&reason=csrf")

    logger.info("gmail/callback: storing token for user_id=%s", user_id)

    if not settings.GMAIL_CLIENT_ID or not settings.GMAIL_CLIENT_SECRET or not settings.GMAIL_REDIRECT_URI:
        return RedirectResponse(f"{frontend_url}/settings?gmail=error&reason=not_configured")

    # Exchange code for tokens
    async with httpx.AsyncClient(timeout=15) as client:
        token_res = await client.post(
            _TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GMAIL_CLIENT_ID,
                "client_secret": settings.GMAIL_CLIENT_SECRET,
                "redirect_uri": settings.GMAIL_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )

    if token_res.status_code != 200:
        logger.error("gmail callback: token exchange failed — %s", token_res.text)
        return RedirectResponse(f"{frontend_url}/settings?gmail=error&reason=token_exchange")

    token_data = token_res.json()
    await _upsert_tokens(
        user_id=user_id,
        access_token=token_data["access_token"],
        refresh_token=token_data.get("refresh_token"),
        expires_in=token_data.get("expires_in", 3600),
    )

    return RedirectResponse(f"{frontend_url}/settings?gmail=connected")


@router.get("/status")
async def gmail_status(x_user_id: str = Header(..., alias="x-user-id")):
    """Check whether the user has connected Gmail."""
    logger.info("gmail/status: checking user_id=%s", x_user_id)
    row = await _get_token_row(x_user_id)
    logger.info("gmail/status: connected=%s", row is not None)
    return JSONResponse({"connected": row is not None})


@router.delete("/disconnect")
async def gmail_disconnect(x_user_id: str = Header(..., alias="x-user-id")):
    """Disconnect Gmail — delete stored tokens and revoke with Google."""
    row = await _get_token_row(x_user_id)
    if row:
        # Revoke access token with Google
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(_REVOKE_URL, params={"token": row["access_token"]})
        except Exception as exc:
            logger.warning("gmail disconnect: revoke failed — %s", exc)

    await _delete_tokens(x_user_id)
    return JSONResponse({"disconnected": True})
