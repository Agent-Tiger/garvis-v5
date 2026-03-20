"""Billing routes: Stripe checkout + webhook."""

import logging

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel

from app.config.settings import settings
from app.services.stripe import construct_webhook_event, create_checkout_session, PLANS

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
        # TODO: update user_plans table via Supabase
        logger.info("User %s subscribed: %s", user_id, sub_id)

    elif etype in ("customer.subscription.deleted", "customer.subscription.paused"):
        # TODO: downgrade user to free
        logger.info("Subscription changed: %s", etype)

    return {"received": True}
