"""Shared FastAPI dependencies."""
import logging
from fastapi import Request, HTTPException
from app.api.middleware.auth import verify_supabase_jwt

logger = logging.getLogger(__name__)


async def optional_auth(request: Request) -> None:
    """Verify JWT if present in Authorization header. Allow guests through.

    If a Bearer token is provided and it fails verification, return 401.
    If no token is provided, the request proceeds as a guest.
    """
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if token:
            payload = verify_supabase_jwt(token)
            if payload is None:
                raise HTTPException(status_code=401, detail="Invalid or expired token")
