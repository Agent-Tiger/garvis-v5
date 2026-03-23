"""Global daily rate limits — shared across ALL users.

Uses Redis atomic INCR with a 24-hour TTL key per service per calendar day.
If Redis is unavailable the check fails open (request allowed).

Usage:
    allowed = await check_global_limit(redis, limit, service="voice")
    if not allowed:
        # return 429 / SSE error event
"""
import logging
from datetime import date

logger = logging.getLogger(__name__)


async def check_global_limit(redis, limit: int, service: str = "voice") -> bool:
    """Atomically increment the daily counter and check against limit.

    Returns True (allowed) when:
    - Redis is None (not configured)
    - Counter is within limit after increment

    Returns False (blocked) when counter exceeds limit.
    """
    if redis is None or limit <= 0:
        return True

    try:
        key = f"global:{service}:{date.today().isoformat()}"
        count = await redis.incr(key)
        if count == 1:
            # First call of the day — set 24-hour TTL
            await redis.expire(key, 86400)
        if count > limit:
            logger.warning("Global daily limit hit: service=%s count=%d limit=%d", service, count, limit)
            return False
        return True
    except Exception as exc:
        logger.warning("global_limits: Redis error (%s) — allowing request", exc)
        return True


async def get_global_usage(redis, service: str = "voice") -> int:
    """Return current call count for today. Returns 0 on error or missing key."""
    if redis is None:
        return 0
    try:
        key = f"global:{service}:{date.today().isoformat()}"
        val = await redis.get(key)
        return int(val) if val else 0
    except Exception:
        return 0
