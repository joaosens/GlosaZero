from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlmodel import Session, select

from app.config import get_settings
from app.db import get_session
from app.models.entities import HealthInsurer, PaymentWebhookEvent, Tenant, UserAccount
from app.modules.saas_auth import (
    TenantContext,
    build_mercadopago_checkout,
    build_pix_emv,
    encode_jwt,
    get_tenant_context,
    hash_password,
    verify_hmac_signature,
    verify_password,
)
from app.schemas.api import (
    AuthLoginRequest,
    AuthMeResponse,
    AuthRegisterRequest,
    AuthTenantSummary,
    AuthTokenResponse,
    AuthUserSummary,
    BillingCheckoutResponse,
    DemoConfirmPaymentRequest,
    DemoLoginRequest,
)
from app.seed import seed_demo_data

router = APIRouter(prefix="/api", tags=["Auth & Billing SaaS"])


def _tenant_summary(tenant: Tenant) -> AuthTenantSummary:
    settings = get_settings()
    return AuthTenantSummary(
        id=tenant.id,
        name=tenant.name,
        plan_tier=tenant.plan_tier,
        subscription_status=tenant.subscription_status,
        upgrade_price_cents=settings.PRO_PLAN_PRICE_CENTS,
    )


def _issue_auth_response(user: UserAccount, tenant: Tenant) -> AuthTokenResponse:
    assert user.id is not None
    token = encode_jwt(
        {
            "sub": str(user.id),
            "tenant_id": tenant.id,
            "email": user.email,
            "name": user.full_name,
            "role": user.role,
        }
    )
    return AuthTokenResponse(
        access_token=token,
        user=AuthUserSummary(id=user.id, email=user.email, full_name=user.full_name),
        tenant=_tenant_summary(tenant),
    )


@router.post("/auth/register", response_model=AuthTokenResponse, status_code=201)
def register_account(
    payload: AuthRegisterRequest,
    session: Session = Depends(get_session),
) -> AuthTokenResponse:
    email_norm = payload.email.strip().lower()
    existing = session.exec(
        select(UserAccount).where(UserAccount.email == email_norm)
    ).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="E-mail já cadastrado.")

    tenant = Tenant(
        id=f"t_{uuid.uuid4().hex[:12]}",
        name=payload.company_name.strip(),
        plan_tier="FREE",
        subscription_status="TRIAL_FREE",
    )
    session.add(tenant)
    session.flush()

    user = UserAccount(
        tenant_id=tenant.id,
        email=email_norm,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="ADMIN",
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    session.refresh(tenant)
    return _issue_auth_response(user, tenant)


@router.post("/auth/login", response_model=AuthTokenResponse)
def login_account(
    payload: AuthLoginRequest,
    session: Session = Depends(get_session),
) -> AuthTokenResponse:
    email_norm = payload.email.strip().lower()
    user = session.exec(
        select(UserAccount).where(UserAccount.email == email_norm)
    ).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Credenciais inválidas.")

    tenant = session.get(Tenant, user.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=401, detail="Workspace do usuário não encontrado.")
    return _issue_auth_response(user, tenant)


@router.post("/auth/demo-login", response_model=AuthTokenResponse)
def demo_quick_login(
    payload: DemoLoginRequest | None = None,
    session: Session = Depends(get_session),
) -> AuthTokenResponse:
    reset_free = payload.reset_to_free if payload is not None else False
    demo_tenant_id = "demo_free"
    tenant = session.get(Tenant, demo_tenant_id)
    if tenant is None:
        tenant = Tenant(
            id=demo_tenant_id,
            name="Clínica Demo (Plano Gratuito)",
            plan_tier="FREE",
            subscription_status="TRIAL_FREE",
        )
        session.add(tenant)
        session.flush()
    elif reset_free:
        tenant.plan_tier = "FREE"
        tenant.subscription_status = "TRIAL_FREE"
        tenant.billing_provider = None
        tenant.external_payment_ref = None
        tenant.unlocked_at = None
        session.add(tenant)
        session.flush()

    demo_email = "demo@glosazero.com.br"
    user = session.exec(
        select(UserAccount).where(UserAccount.email == demo_email)
    ).first()
    if user is None:
        user = UserAccount(
            tenant_id=demo_tenant_id,
            email=demo_email,
            full_name="Faturista Demo",
            password_hash=hash_password("demo1234"),
            role="ADMIN",
        )
        session.add(user)
        session.flush()
    session.commit()
    session.refresh(user)
    session.refresh(tenant)

    has_insurer = session.exec(
        select(HealthInsurer).where(HealthInsurer.tenant_id == demo_tenant_id)
    ).first() is not None
    if not has_insurer:
        seed_demo_data(session, force=True, tenant_id=demo_tenant_id)

    return _issue_auth_response(user, tenant)


@router.get("/auth/me", response_model=AuthMeResponse)
def auth_me(ctx: TenantContext = Depends(get_tenant_context)) -> AuthMeResponse:
    settings = get_settings()
    return AuthMeResponse(
        is_authenticated=ctx.is_authenticated,
        user=AuthUserSummary(
            id=ctx.user_id,
            email=ctx.user_email,
            full_name=ctx.user_name,
        ),
        tenant=AuthTenantSummary(
            id=ctx.tenant_id,
            name=ctx.tenant_name,
            plan_tier=ctx.plan_tier,
            subscription_status=ctx.subscription_status,
            upgrade_price_cents=settings.PRO_PLAN_PRICE_CENTS,
        ),
    )


@router.post("/billing/checkout", response_model=BillingCheckoutResponse)
def create_checkout(ctx: TenantContext = Depends(get_tenant_context)) -> BillingCheckoutResponse:
    settings = get_settings()
    txid = f"GZ{ctx.tenant_id[:16].upper()}"
    pref_id, checkout_url = build_mercadopago_checkout(
        ctx.tenant_id, settings.PRO_PLAN_PRICE_CENTS
    )
    return BillingCheckoutResponse(
        tenant_id=ctx.tenant_id,
        plan_tier=ctx.plan_tier,
        upgrade_price_cents=settings.PRO_PLAN_PRICE_CENTS,
        txid=txid,
        pix_copy_paste=build_pix_emv(ctx.tenant_id, settings.PRO_PLAN_PRICE_CENTS),
        stripe_session_id=f"cs_live_{uuid.uuid4().hex[:18]}",
        provider="MERCADOPAGO",
        mercadopago_preference_id=pref_id,
        checkout_url=checkout_url,
        pix_key=settings.PIX_KEY,
        pix_expiration_minutes=30,
    )


def _apply_pro_upgrade(
    session: Session,
    *,
    event_id: str,
    provider: str,
    tenant_id: str,
    amount_cents: int,
    external_ref: str,
    raw_payload: str,
) -> dict:
    tenant = session.get(Tenant, tenant_id)
    if tenant is None:
        raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} não encontrado.")

    existing_evt = session.exec(
        select(PaymentWebhookEvent).where(PaymentWebhookEvent.event_id == event_id)
    ).first()
    if existing_evt is None:
        session.add(
            PaymentWebhookEvent(
                event_id=event_id,
                provider=provider,
                tenant_id=tenant_id,
                amount_cents=amount_cents,
                status="PAID",
                payload_json=raw_payload,
            )
        )

    tenant.plan_tier = "PRO"
    tenant.subscription_status = "ACTIVE_PRO"
    tenant.billing_provider = provider
    tenant.external_payment_ref = external_ref
    tenant.unlocked_at = datetime.now(timezone.utc)
    session.add(tenant)
    session.commit()
    session.refresh(tenant)

    return {
        "status": "upgraded",
        "tenant_id": tenant.id,
        "plan_tier": tenant.plan_tier,
        "subscription_status": tenant.subscription_status,
        "provider": provider,
        "event_id": event_id,
    }


@router.post("/billing/webhooks/pix")
async def pix_webhook(
    request: Request,
    x_webhook_signature: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> dict:
    settings = get_settings()
    raw_body = await request.body()
    if not verify_hmac_signature(raw_body, x_webhook_signature):
        raise HTTPException(status_code=401, detail="Assinatura HMAC Pix inválida.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Payload JSON Pix inválido.") from exc

    status_str = str(payload.get("status", "PAID")).upper()
    if status_str not in ("PAID", "CONCLUIDA", "SETTLED"):
        return {"status": "ignored", "reason": status_str}

    tenant_id = str(payload.get("tenant_id") or "")
    event_id = str(payload.get("event_id") or payload.get("txid") or uuid.uuid4().hex)
    amount_cents = int(payload.get("amount_cents") or settings.PRO_PLAN_PRICE_CENTS)
    txid = str(payload.get("txid") or event_id)

    return _apply_pro_upgrade(
        session,
        event_id=event_id,
        provider="PIX",
        tenant_id=tenant_id,
        amount_cents=amount_cents,
        external_ref=txid,
        raw_payload=raw_body.decode("utf-8", errors="replace"),
    )


@router.post("/billing/webhooks/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> dict:
    settings = get_settings()
    raw_body = await request.body()
    if not verify_hmac_signature(raw_body, stripe_signature):
        raise HTTPException(status_code=401, detail="Assinatura Stripe-Signature inválida.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Payload JSON Stripe inválido.") from exc

    evt_type = str(payload.get("type") or "checkout.session.completed")
    if evt_type not in ("checkout.session.completed", "invoice.paid"):
        return {"status": "ignored", "type": evt_type}

    data_obj = payload.get("data", {}).get("object", {})
    metadata = data_obj.get("metadata", {})
    tenant_id = str(
        data_obj.get("client_reference_id")
        or metadata.get("tenant_id")
        or payload.get("tenant_id")
        or ""
    )
    event_id = str(payload.get("id") or data_obj.get("id") or uuid.uuid4().hex)
    amount_cents = int(data_obj.get("amount_total") or settings.PRO_PLAN_PRICE_CENTS)
    session_ref = str(data_obj.get("id") or event_id)

    return _apply_pro_upgrade(
        session,
        event_id=event_id,
        provider="STRIPE",
        tenant_id=tenant_id,
        amount_cents=amount_cents,
        external_ref=session_ref,
        raw_payload=raw_body.decode("utf-8", errors="replace"),
    )


@router.post("/billing/webhooks/mercadopago")
async def mercadopago_webhook(
    request: Request,
    x_webhook_signature: str | None = Header(default=None),
    x_signature: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> dict:
    settings = get_settings()
    raw_body = await request.body()
    sig_header = x_webhook_signature or x_signature
    if not verify_hmac_signature(raw_body, sig_header):
        raise HTTPException(status_code=401, detail="Assinatura HMAC Mercado Pago inválida.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Payload JSON Mercado Pago inválido.") from exc

    status_str = str(payload.get("status") or payload.get("action") or "approved").upper()
    if status_str not in ("APPROVED", "PAID", "PAYMENT.UPDATED", "PAYMENT.CREATED"):
        return {"status": "ignored", "reason": status_str}

    data_obj = payload.get("data", {}) if isinstance(payload.get("data"), dict) else {}
    tenant_id = str(
        payload.get("tenant_id")
        or payload.get("external_reference")
        or data_obj.get("external_reference")
        or ""
    )
    event_id = str(payload.get("id") or data_obj.get("id") or uuid.uuid4().hex)
    amount_cents = int(payload.get("amount_cents") or settings.PRO_PLAN_PRICE_CENTS)

    return _apply_pro_upgrade(
        session,
        event_id=event_id,
        provider="MERCADOPAGO",
        tenant_id=tenant_id,
        amount_cents=amount_cents,
        external_ref=event_id,
        raw_payload=raw_body.decode("utf-8", errors="replace"),
    )


@router.post("/billing/demo-confirm-payment")
def demo_confirm_payment(
    payload: DemoConfirmPaymentRequest,
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> dict:
    settings = get_settings()
    event_id = f"demo_{payload.provider.lower()}_{ctx.tenant_id}_{uuid.uuid4().hex[:8]}"
    return _apply_pro_upgrade(
        session,
        event_id=event_id,
        provider=payload.provider,
        tenant_id=ctx.tenant_id,
        amount_cents=settings.PRO_PLAN_PRICE_CENTS,
        external_ref=event_id,
        raw_payload=json.dumps({"demo_confirm": True, "provider": payload.provider}),
    )
