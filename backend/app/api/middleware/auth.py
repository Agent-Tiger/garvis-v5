"""JWT verification middleware/helper for Supabase-issued tokens."""

import logging

import jwt

from app.config.settings import settings

logger = logging.getLogger(__name__)


def verify_supabase_jwt(token: str) -> dict | None:
    """Verify a Supabase JWT and return the payload, or None if invalid.

    If SUPABASE_JWT_SECRET is not configured, falls back to unverified decode
    with a warning (preserves backward compatibility during setup).
    """
    if not token:
        return None

    if not settings.SUPABASE_JWT_SECRET:
        logger.warning("SUPABASE_JWT_SECRET not set — JWT verification disabled")
        payload = jwt.decode(token, options={"verify_signature": False})
        return payload

    try:
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            options={"verify_exp": True},
        )
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
