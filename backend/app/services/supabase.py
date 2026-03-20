from supabase import AsyncClient, acreate_client
from app.config.settings import settings

_client: AsyncClient | None = None


async def get_supabase() -> AsyncClient | None:
    global _client
    if _client is None and settings.SUPABASE_URL and settings.SUPABASE_KEY:
        _client = await acreate_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
    return _client
