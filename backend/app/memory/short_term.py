import json
import logging

logger = logging.getLogger(__name__)

_TTL_SECONDS = 86400  # 24 hours


class SessionMemory:
    """Redis-backed session memory for short-term conversation history.

    Stores conversation turns in a Redis list keyed by session ID.
    All methods silently no-op if Redis credentials are not provided.
    """

    def __init__(self, session_id: str, redis_url: str | None, redis_token: str | None):
        self.session_id = session_id
        self._redis_url = redis_url
        self._redis_token = redis_token
        self._redis = None

        if redis_url and redis_token:
            try:
                from upstash_redis.asyncio import Redis  # type: ignore

                self._redis = Redis(url=redis_url, token=redis_token)
            except ImportError:
                logger.warning(
                    "SessionMemory: upstash_redis not installed — memory disabled"
                )
            except Exception as exc:
                logger.warning("SessionMemory: Redis init error — %s", exc)

    @property
    def _key(self) -> str:
        return f"session:{self.session_id}:turns"

    async def save_turn(self, user_text: str, assistant_text: str) -> None:
        """Append a conversation turn to the session history."""
        if self._redis is None:
            return

        turn = json.dumps(
            [
                {"role": "user", "content": user_text},
                {"role": "assistant", "content": assistant_text},
            ]
        )

        try:
            await self._redis.rpush(self._key, turn)
            await self._redis.expire(self._key, _TTL_SECONDS)
        except Exception as exc:
            logger.warning("SessionMemory.save_turn: Redis error — %s", exc)

    async def get_turns(self, limit: int = 20) -> list[dict]:
        """Retrieve the last `limit` turns from session history.

        Returns a flat list of {role, content} dicts.
        """
        if self._redis is None:
            return []

        try:
            # LRANGE: get last `limit` encoded turn-pairs
            raw_items = await self._redis.lrange(self._key, -limit, -1)
            turns: list[dict] = []
            for item in raw_items:
                try:
                    pair = json.loads(item)
                    if isinstance(pair, list):
                        turns.extend(pair)
                    elif isinstance(pair, dict):
                        turns.append(pair)
                except json.JSONDecodeError:
                    logger.warning("SessionMemory: could not decode turn item")
            return turns
        except Exception as exc:
            logger.warning("SessionMemory.get_turns: Redis error — %s", exc)
            return []

    async def clear(self) -> None:
        """Delete all turns for this session."""
        if self._redis is None:
            return

        try:
            await self._redis.delete(self._key)
        except Exception as exc:
            logger.warning("SessionMemory.clear: Redis error — %s", exc)
