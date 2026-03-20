"""Stripe client and plan utilities."""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

PLANS = {
    "free": {
        "voice_seconds_limit": 1200,   # 20 min / day
        "doc_limit": 0,
        "features": ["web_search"],
    },
    "pro": {
        "voice_seconds_limit": 18000,  # 300 min / month
        "doc_limit": 50,
        "features": ["web_search", "document_qa", "memory_operation", "financial_data"],
    },
}


def get_stripe():
    """Return an initialised stripe module or None if key is missing."""
    from app.config.settings import settings
    if not settings.STRIPE_SECRET_KEY:
        return None
    try:
        import stripe
        stripe.api_key = settings.STRIPE_SECRET_KEY
        return stripe
    except ImportError:
        logger.warning("stripe package not installed")
        return None


async def create_checkout_session(
    user_id: str,
    price_id: str,
    success_url: str,
    cancel_url: str,
) -> Optional[str]:
    """Create a Stripe Checkout session and return its URL."""
    stripe = get_stripe()
    if stripe is None:
        return None
    try:
        session = stripe.checkout.Session.create(
            mode               = "subscription",
            line_items         = [{"price": price_id, "quantity": 1}],
            success_url        = success_url,
            cancel_url         = cancel_url,
            client_reference_id = user_id,
        )
        return session.url
    except Exception as exc:
        logger.error("Stripe checkout error: %s", exc)
        return None


def construct_webhook_event(payload: bytes, sig_header: str, webhook_secret: str):
    """Parse and verify a Stripe webhook event."""
    stripe = get_stripe()
    if stripe is None:
        return None
    try:
        return stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
    except Exception as exc:
        logger.error("Webhook verification failed: %s", exc)
        return None
