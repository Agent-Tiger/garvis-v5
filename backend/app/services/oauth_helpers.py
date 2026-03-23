"""Shared OAuth CSRF helpers used by all OAuth route modules."""

import hashlib
import hmac
import logging

from fastapi import HTTPException

from app.config.settings import settings

logger = logging.getLogger(__name__)


def sign_state(user_id: str) -> str:
    """Return HMAC-signed state param: user_id|signature"""
    secret = settings.GMAIL_STATE_SECRET
    if not secret:
        logger.error("GMAIL_STATE_SECRET not configured — OAuth CSRF protection is disabled")
        raise HTTPException(status_code=503, detail="OAuth not configured")
    secret = secret.encode()
    sig = hmac.new(secret, user_id.encode(), hashlib.sha256).hexdigest()
    return f"{user_id}|{sig}"


def verify_state(state: str) -> str:
    """Verify HMAC state param and return user_id, or raise HTTPException on tamper."""
    try:
        user_id, sig = state.split("|", 1)
    except ValueError:
        raise HTTPException(400, "Invalid state param")
    expected = sign_state(user_id)
    if not hmac.compare_digest(state, expected):
        raise HTTPException(400, "State signature mismatch — possible CSRF")
    return user_id
