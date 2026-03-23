"""Shared OAuth token manager for all third-party integrations.

Handles token storage/retrieval/refresh against Supabase user_oauth_tokens table.
The provider column distinguishes between: 'gmail', 'calendar', 'notion', 'slack'.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

_DEFAULT_TOKEN_URL = "https://oauth2.googleapis.com/token"


class OAuthTokenManager:
    def __init__(self, supabase_url: str | None, supabase_key: str | None):
        self._supabase_url = supabase_url
        self._supabase_key = supabase_key

    def _sb_headers(self) -> dict:
        return {
            "apikey": self._supabase_key or "",
            "Authorization": f"Bearer {self._supabase_key or ''}",
            "Content-Type": "application/json",
        }

    async def get_valid_token(
        self,
        user_id: str,
        provider: str,
        client_id: str | None = None,
        client_secret: str | None = None,
        token_url: str = _DEFAULT_TOKEN_URL,
    ) -> str | None:
        """Get a valid access token, refreshing if expired. Returns None if not connected."""
        if not self._supabase_url or not self._supabase_key:
            logger.warning("%s: Supabase not configured", provider)
            return None

        headers = self._sb_headers()

        async with httpx.AsyncClient(timeout=10) as client:
            # Fetch token row
            res = await client.get(
                f"{self._supabase_url}/rest/v1/user_oauth_tokens",
                headers=headers,
                params={
                    "user_id": f"eq.{user_id}",
                    "provider": f"eq.{provider}",
                    "select": "access_token,refresh_token,expires_at",
                },
            )
            logger.info(
                "get_valid_token: provider=%s user_id=%s status=%s rows=%s",
                provider, user_id, res.status_code,
                len(res.json()) if res.status_code == 200 else "err",
            )
            if res.status_code != 200 or not res.json():
                logger.warning("get_valid_token: no row found for provider=%s user_id=%s", provider, user_id)
                return None

            row = res.json()[0]
            access_token: str = row["access_token"]
            refresh_token: Optional[str] = row.get("refresh_token")
            expires_at_str: Optional[str] = row.get("expires_at")

            logger.info(
                "get_valid_token: provider=%s has_access_token=%s has_refresh_token=%s expires_at=%s",
                provider, bool(access_token), bool(refresh_token), expires_at_str,
            )

            # Check if expired (within 60s buffer)
            needs_refresh = False
            if expires_at_str:
                try:
                    expires_at = datetime.fromisoformat(expires_at_str.replace("Z", "+00:00"))
                    now = datetime.now(tz=timezone.utc)
                    secs_left = (expires_at - now).total_seconds()
                    needs_refresh = secs_left < 60
                    logger.info("get_valid_token: provider=%s secs_left=%.0f needs_refresh=%s", provider, secs_left, needs_refresh)
                except Exception as exc:
                    logger.warning("get_valid_token: provider=%s expires_at parse error — %s", provider, exc)
                    needs_refresh = True

            if needs_refresh:
                if not refresh_token or not client_id or not client_secret:
                    logger.warning(
                        "get_valid_token: provider=%s token expired, cannot refresh — "
                        "refresh_token=%s client_id=%s client_secret=%s",
                        provider, bool(refresh_token), bool(client_id), bool(client_secret),
                    )
                    return None

                refresh_res = await client.post(
                    token_url,
                    data={
                        "grant_type": "refresh_token",
                        "refresh_token": refresh_token,
                        "client_id": client_id,
                        "client_secret": client_secret,
                    },
                )
                if refresh_res.status_code != 200:
                    logger.warning(
                        "%s: token refresh failed — %s", provider, refresh_res.text
                    )
                    return None

                refresh_data = refresh_res.json()
                access_token = refresh_data["access_token"]
                new_expires_in: int = refresh_data.get("expires_in", 3600)
                new_expires_at = datetime.now(tz=timezone.utc) + timedelta(seconds=new_expires_in)

                # Update row in Supabase
                await client.patch(
                    f"{self._supabase_url}/rest/v1/user_oauth_tokens",
                    headers=headers,
                    params={
                        "user_id": f"eq.{user_id}",
                        "provider": f"eq.{provider}",
                    },
                    json={
                        "access_token": access_token,
                        "expires_at": new_expires_at.isoformat(),
                        "updated_at": datetime.now(tz=timezone.utc).isoformat(),
                    },
                )

            return access_token

    async def store_tokens(
        self,
        user_id: str,
        provider: str,
        access_token: str,
        refresh_token: str | None,
        expires_in: int,
    ) -> None:
        """Upsert tokens to Supabase."""
        if not self._supabase_url or not self._supabase_key:
            logger.warning("%s: Supabase not configured, tokens not stored", provider)
            return

        expires_at = (
            datetime.now(tz=timezone.utc) + timedelta(seconds=expires_in)
        ).isoformat()
        payload = {
            "user_id": user_id,
            "provider": provider,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_at": expires_at,
            "updated_at": datetime.now(tz=timezone.utc).isoformat(),
        }

        async with httpx.AsyncClient(timeout=10) as client:
            res = await client.post(
                f"{self._supabase_url}/rest/v1/user_oauth_tokens",
                headers={
                    **self._sb_headers(),
                    "Prefer": "resolution=merge-duplicates,return=representation",
                },
                json=payload,
            )
            logger.info(
                "%s: upsert tokens status=%s body=%s",
                provider,
                res.status_code,
                res.text[:200],
            )
            if res.status_code not in (200, 201, 204):
                logger.error(
                    "%s: upsert tokens FAILED — status=%s body=%s",
                    provider,
                    res.status_code,
                    res.text,
                )

    async def delete_tokens(self, user_id: str, provider: str) -> None:
        """Delete tokens for a user/provider."""
        if not self._supabase_url or not self._supabase_key:
            return
        async with httpx.AsyncClient(timeout=10) as client:
            await client.delete(
                f"{self._supabase_url}/rest/v1/user_oauth_tokens",
                headers=self._sb_headers(),
                params={
                    "user_id": f"eq.{user_id}",
                    "provider": f"eq.{provider}",
                },
            )

    async def get_token_row(self, user_id: str, provider: str) -> dict | None:
        """Check if a token exists (for status checks)."""
        if not self._supabase_url or not self._supabase_key:
            return None
        async with httpx.AsyncClient(timeout=10) as client:
            res = await client.get(
                f"{self._supabase_url}/rest/v1/user_oauth_tokens",
                headers=self._sb_headers(),
                params={
                    "user_id": f"eq.{user_id}",
                    "provider": f"eq.{provider}",
                    "select": "access_token,refresh_token,expires_at",
                },
            )
            rows = res.json() if res.status_code == 200 else []
            return rows[0] if rows else None

    async def revoke_and_delete(
        self,
        user_id: str,
        provider: str,
        revoke_url: str | None = None,
    ) -> None:
        """Revoke token with provider and delete from Supabase."""
        row = await self.get_token_row(user_id, provider)
        if row and revoke_url:
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    await client.post(
                        revoke_url,
                        params={"token": row["access_token"]},
                    )
            except Exception as exc:
                logger.warning(
                    "%s disconnect: revoke failed — %s", provider, exc
                )

        await self.delete_tokens(user_id, provider)


def get_token_manager(settings) -> OAuthTokenManager:
    return OAuthTokenManager(settings.SUPABASE_URL, settings.SUPABASE_KEY)
