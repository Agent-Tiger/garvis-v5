"""Usage tracking service — reads/writes user_plans in Supabase."""
import logging
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

# Plan limits
PLANS = {
    "free": {
        "voice_seconds_limit": 1200,    # 20 min/day
        "doc_limit": 3,                  # 3 documents
        "reset_interval": "daily",
    },
    "pro": {
        "voice_seconds_limit": 18000,   # 300 min/month
        "doc_limit": 50,
        "reset_interval": "monthly",
    },
}


async def _get_async_client(supabase_url: str, supabase_key: str):
    """Create a Supabase async client. Returns None if credentials missing."""
    if not supabase_url or not supabase_key:
        return None
    try:
        from supabase import acreate_client
        return await acreate_client(supabase_url, supabase_key)
    except Exception as exc:
        logger.debug("_get_async_client: %s", exc)
        return None


async def get_or_create_user_plan(user_id: str, supabase_url: str, supabase_key: str) -> dict:
    """Get user plan from Supabase, creating free plan record if first time."""
    if not supabase_url or not supabase_key:
        return {
            "plan": "free",
            "voice_seconds_used": 0,
            "voice_seconds_limit": 1200,
            "doc_count": 0,
            "doc_limit": 3,
        }

    try:
        client = await _get_async_client(supabase_url, supabase_key)
        if client is None:
            return {}

        result = await client.table("user_plans").select("*").eq("user_id", user_id).maybe_single().execute()
        row = result.data if result else None

        if row and row.get("reset_at"):
            reset_at = datetime.fromisoformat(row["reset_at"].replace("Z", "+00:00"))
            if datetime.now(timezone.utc) > reset_at:
                # Reset usage counter
                plan = row.get("plan", "free")
                interval = timedelta(days=1) if plan == "free" else timedelta(days=30)
                await client.table("user_plans").update({
                    "voice_seconds_used": 0,
                    "reset_at": (datetime.now(timezone.utc) + interval).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }).eq("user_id", user_id).execute()
                row["voice_seconds_used"] = 0

        return row or {}

    except Exception as exc:
        logger.debug("get_or_create_user_plan: %s (will use defaults)", exc)
        return {}


async def create_free_plan(user_id: str, supabase_url: str, supabase_key: str) -> None:
    """Create a free plan record for a new user. No-op if already exists."""
    if not supabase_url or not supabase_key:
        return
    try:
        client = await _get_async_client(supabase_url, supabase_key)
        if client is None:
            return
        await client.table("user_plans").upsert({
            "user_id": user_id,
            "plan": "free",
            "voice_seconds_used": 0,
            "voice_seconds_limit": 1200,
            "doc_count": 0,
            "doc_limit": 3,
            "reset_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        }, on_conflict="user_id").execute()
    except Exception as exc:
        logger.debug("create_free_plan: %s", exc)


async def check_voice_limit(user_id: str, supabase_url: str, supabase_key: str) -> tuple[bool, str]:
    """
    Check if user has voice quota remaining.
    Returns (allowed: bool, reason: str).
    Always allows if Supabase not configured (graceful degradation).
    """
    if not supabase_url or not supabase_key:
        return True, ""

    try:
        plan = await get_or_create_user_plan(user_id, supabase_url, supabase_key)
        if not plan:
            return True, ""  # New user — allow

        used  = plan.get("voice_seconds_used", 0)
        limit = plan.get("voice_seconds_limit", 1200)

        if used >= limit:
            plan_name = plan.get("plan", "free")
            if plan_name == "free":
                return False, "Daily voice limit reached (20 min). Upgrade to Pro for 300 min/month."
            else:
                return False, "Monthly voice limit reached."
        return True, ""
    except Exception as exc:
        logger.debug("check_voice_limit: %s", exc)
        return True, ""  # Fail open


async def increment_voice_usage(user_id: str, seconds: int, supabase_url: str, supabase_key: str) -> None:
    """Increment voice usage by given seconds. Fire-and-forget safe."""
    if not supabase_url or not supabase_key or seconds <= 0:
        return
    try:
        client = await _get_async_client(supabase_url, supabase_key)
        if client is None:
            return
        # Try atomic RPC first, fall back to read-modify-write
        try:
            await client.rpc(
                "increment_voice_seconds",
                {"p_user_id": user_id, "p_seconds": seconds},
            ).execute()
        except Exception:
            # Fallback: read-modify-write
            result = await client.table("user_plans").select("voice_seconds_used").eq("user_id", user_id).maybe_single().execute()
            current = result.data.get("voice_seconds_used", 0) if (result and result.data) else 0
            await client.table("user_plans").update({"voice_seconds_used": current + seconds}).eq("user_id", user_id).execute()
    except Exception as exc:
        logger.debug("increment_voice_usage: %s", exc)


async def check_doc_limit(user_id: str, supabase_url: str, supabase_key: str) -> tuple[bool, str]:
    """Check if user can upload another document."""
    if not supabase_url or not supabase_key:
        return True, ""
    try:
        plan = await get_or_create_user_plan(user_id, supabase_url, supabase_key)
        if not plan:
            return True, ""
        count = plan.get("doc_count", 0)
        limit = plan.get("doc_limit", 3)
        if count >= limit:
            plan_name = plan.get("plan", "free")
            if plan_name == "free":
                return False, f"Document limit reached ({limit} docs on free plan). Upgrade to Pro for 50 documents."
            else:
                return False, f"Document limit reached ({limit} docs)."
        return True, ""
    except Exception as exc:
        logger.debug("check_doc_limit: %s", exc)
        return True, ""


async def increment_doc_count(user_id: str, supabase_url: str, supabase_key: str) -> None:
    """Increment document count by 1."""
    if not supabase_url or not supabase_key:
        return
    try:
        client = await _get_async_client(supabase_url, supabase_key)
        if client is None:
            return
        result = await client.table("user_plans").select("doc_count").eq("user_id", user_id).maybe_single().execute()
        current = result.data.get("doc_count", 0) if (result and result.data) else 0
        await client.table("user_plans").update({"doc_count": current + 1}).eq("user_id", user_id).execute()
    except Exception as exc:
        logger.debug("increment_doc_count: %s", exc)


async def upgrade_user_to_pro(
    user_id: str,
    stripe_customer_id: str,
    stripe_sub_id: str,
    supabase_url: str,
    supabase_key: str,
) -> None:
    """Called from billing webhook when user subscribes to Pro."""
    if not supabase_url or not supabase_key:
        return
    try:
        client = await _get_async_client(supabase_url, supabase_key)
        if client is None:
            return
        await client.table("user_plans").upsert({
            "user_id": user_id,
            "plan": "pro",
            "stripe_customer_id": stripe_customer_id,
            "stripe_sub_id": stripe_sub_id,
            "voice_seconds_limit": 18000,
            "doc_limit": 50,
            "reset_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }, on_conflict="user_id").execute()
        logger.info("Upgraded user %s to pro", user_id)
    except Exception as exc:
        logger.error("upgrade_user_to_pro failed: %s", exc)


async def downgrade_user_to_free(user_id: str, supabase_url: str, supabase_key: str) -> None:
    """Called from billing webhook when subscription ends."""
    if not supabase_url or not supabase_key:
        return
    try:
        client = await _get_async_client(supabase_url, supabase_key)
        if client is None:
            return
        await client.table("user_plans").update({
            "plan": "free",
            "stripe_sub_id": None,
            "voice_seconds_limit": 1200,
            "doc_limit": 3,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }).eq("user_id", user_id).execute()
        logger.info("Downgraded user %s to free", user_id)
    except Exception as exc:
        logger.error("downgrade_user_to_free failed: %s", exc)
