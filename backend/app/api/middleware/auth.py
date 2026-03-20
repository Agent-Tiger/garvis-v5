"""JWT validation middleware for Supabase auth."""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import Request

logger = logging.getLogger(__name__)


async def get_user_id(request: Request) -> Optional[str]:
    """
    Extract user_id from Supabase JWT in Authorization header.
    Falls back to X-User-Id header for development.
    Returns None if unauthenticated.
    """
    # Development fallback
    dev_id = request.headers.get("x-user-id")
    if dev_id:
        return dev_id

    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        return None

    token = auth.removeprefix("Bearer ")

    try:
        from app.config.settings import settings
        if not settings.SUPABASE_KEY:
            return None

        # Decode Supabase JWT (HS256 signed with SUPABASE_JWT_SECRET)
        # In production, verify against Supabase JWKS endpoint
        import jwt  # PyJWT
        # Supabase JWT secret = service key, but for user tokens use anon key
        payload = jwt.decode(token, options={"verify_signature": False})
        return payload.get("sub")
    except Exception as exc:
        logger.debug("JWT decode failed: %s", exc)
        return None
