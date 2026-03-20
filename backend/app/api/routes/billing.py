"""Billing routes: Stripe checkout + webhook."""

import logging

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel

from app.config.settings import settings
from app.services.stripe import construct_webhook_event, create_checkout_session, PLANS
from app.services.usage import upgrade_user_to_pro, downgrade_user_to_free, get_or_create_user_plan

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/billing", tags=["billing"])

PRO_PRICE_ID = "price_REPLACE_WITH_YOUR_STRIPE_PRICE_ID"  # set via env later


class CheckoutRequest(BaseModel):
    price_id:    str
    success_url: str
    cancel_url:  str


@router.post("/checkout")
async def create_checkout(
    body: CheckoutRequest,
    x_user_id: str = Header(default="anonymous"),
):
    url = await create_checkout_session(
        user_id     = x_user_id,
        price_id    = body.price_id,
        success_url = body.success_url,
        cancel_url  = body.cancel_url,
    )
    if url is None:
        raise HTTPException(503, "Billing not configured")
    return {"url": url}


@router.get("/plans")
async def list_plans():
    return PLANS


@router.get("/usage")
async def get_usage(x_user_id: str = Header(default="anonymous")):
    """Return current user's usage stats."""
    plan = await get_or_create_user_plan(x_user_id, settings.SUPABASE_URL, settings.SUPABASE_KEY)
    if not plan:
        return {
            "plan": "free",
            "voice_seconds_used": 0,
            "voice_seconds_limit": 1200,
            "doc_count": 0,
            "doc_limit": 3,
        }
    return {
        "plan": plan.get("plan", "free"),
        "voice_seconds_used": plan.get("voice_seconds_used", 0),
        "voice_seconds_limit": plan.get("voice_seconds_limit", 1200),
        "doc_count": plan.get("doc_count", 0),
        "doc_limit": plan.get("doc_limit", 3),
        "reset_at": plan.get("reset_at"),
    }


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(alias="stripe-signature", default=""),
):
    if not settings.STRIPE_WEBHOOK_SECRET:
        raise HTTPException(503, "Webhook not configured")

    payload = await request.body()
    event   = construct_webhook_event(payload, stripe_signature, settings.STRIPE_WEBHOOK_SECRET)

    if event is None:
        raise HTTPException(400, "Invalid webhook signature")

    etype = event["type"]
    logger.info("Stripe event: %s", etype)

    if etype == "checkout.session.completed":
        session = event["data"]["object"]
        user_id = session.get("client_reference_id", "")
        sub_id  = session.get("subscription", "")
        customer_id = session.get("customer", "")
        if user_id:
            await upgrade_user_to_pro(
                user_id=user_id,
                stripe_customer_id=customer_id,
                stripe_sub_id=sub_id,
                supabase_url=settings.SUPABASE_URL,
                supabase_key=settings.SUPABASE_KEY,
            )
            logger.info("Upgraded user %s to pro (sub=%s)", user_id, sub_id)

    elif etype in ("customer.subscription.deleted", "customer.subscription.paused"):
        sub_obj = event["data"]["object"]
        customer_id = sub_obj.get("customer", "")
        # Look up user by stripe customer ID
        if customer_id and settings.SUPABASE_URL and settings.SUPABASE_KEY:
            try:
                from supabase import acreate_client
                client = await acreate_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
                result = await client.table("user_plans").select("user_id").eq("stripe_customer_id", customer_id).maybe_single().execute()
                if result and result.data:
                    await downgrade_user_to_free(
                        user_id=result.data["user_id"],
                        supabase_url=settings.SUPABASE_URL,
                        supabase_key=settings.SUPABASE_KEY,
                    )
            except Exception as exc:
                logger.error("Downgrade lookup failed: %s", exc)
        logger.info("Subscription changed: %s for customer %s", etype, customer_id)

    return {"received": True}
