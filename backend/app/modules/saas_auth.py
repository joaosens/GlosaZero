from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import Depends, Header, HTTPException, Query
from sqlmodel import Session

from app.config import get_settings
from app.db import get_session
from app.models.entities import Tenant, UserAccount


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    tenant_name: str
    plan_tier: str
    subscription_status: str
    user_id: Optional[int]
    user_email: Optional[str]
    user_name: Optional[str]
    is_authenticated: bool


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256$120000${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    iterations = int(parts[1])
    salt = parts[2]
    expected_hex = parts[3]
    dk = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
    )
    return hmac.compare_digest(dk.hex(), expected_hex)


_JWT_HASHES = {
    "HS256": hashlib.sha256,
    "HS384": hashlib.sha384,
    "HS512": hashlib.sha512,
}


def encode_jwt(payload: dict[str, Any], secret: str | None = None, exp_seconds: int | None = None) -> str:
    settings = get_settings()
    key = (secret or settings.JWT_SECRET).encode("utf-8")
    alg = settings.JWT_ALGORITHM.upper()
    hash_fn = _JWT_HASHES.get(alg, hashlib.sha256)
    ttl = exp_seconds if exp_seconds is not None else settings.jwt_exp_seconds
    now_ts = int(datetime.now(timezone.utc).timestamp())
    body_claims = dict(payload)
    body_claims.setdefault("iat", now_ts)
    body_claims.setdefault("exp", now_ts + ttl)

    header_b64 = _b64url_encode(json.dumps({"alg": alg, "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(body_claims, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(key, signing_input, hash_fn).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_jwt(token: str, secret: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    key = (secret or settings.JWT_SECRET).encode("utf-8")
    alg = settings.JWT_ALGORITHM.upper()
    hash_fn = _JWT_HASHES.get(alg, hashlib.sha256)
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=401, detail="Token JWT inválido.")
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = _b64url_encode(hmac.new(key, signing_input, hash_fn).digest())
    if not hmac.compare_digest(expected_sig, sig_b64):
        raise HTTPException(status_code=401, detail="Assinatura JWT inválida.")

    try:
        claims = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Payload JWT corrompido.") from exc

    now_ts = int(datetime.now(timezone.utc).timestamp())
    exp = int(claims.get("exp", 0))
    if exp <= now_ts:
        raise HTTPException(status_code=401, detail="Sessão JWT expirada.")
    return claims


def ensure_default_tenant(session: Session) -> Tenant:
    tenant = session.get(Tenant, "default")
    if tenant is None:
        tenant = Tenant(
            id="default",
            name="Clínica Local Padrão",
            plan_tier="PRO",
            subscription_status="ACTIVE_PRO",
            billing_provider="LOCAL_DEFAULT",
        )
        session.add(tenant)
        session.commit()
        session.refresh(tenant)
    return tenant


def build_mercadopago_checkout(tenant_id: str, amount_cents: int) -> tuple[str, str]:
    clean_tenant = "".join(ch for ch in tenant_id.upper() if ch.isalnum())[:12] or "DEFAULT"
    pref_id = f"MP-GZ-{clean_tenant}-{amount_cents}"
    checkout_url = f"https://www.mercadopago.com.br/checkout/v1/redirect?pref_id={pref_id}"
    return pref_id, checkout_url


def build_pix_emv(tenant_id: str, amount_cents: int, product_name: str = "GLOSAZERO PRO") -> str:
    settings = get_settings()
    reais = f"{amount_cents // 100}.{amount_cents % 100:02d}"
    txid = f"GZ{tenant_id[:16].upper()}"[:14]
    pix_key = settings.PIX_KEY.strip()
    city = settings.PIX_MERCHANT_CITY.strip()[:15].upper()
    merchant_name = product_name[:16]
    mai_value = f"0014BR.GOV.BCB.PIX01{len(pix_key):02d}{pix_key}"
    mai_tlv = f"26{len(mai_value):02d}{mai_value}"
    merchant_tlv = f"59{len(merchant_name):02d}{merchant_name}"
    city_tlv = f"60{len(city):02d}{city}"
    add_data_val = f"05{len(txid):02d}{txid}"
    add_data_tlv = f"62{len(add_data_val):02d}{add_data_val}"
    return (
        f"000201{mai_tlv}52040000530398654{len(reais):02d}{reais}"
        f"5802BR{merchant_tlv}{city_tlv}{add_data_tlv}6304B2C3"
    )


def verify_hmac_signature(raw_body: bytes, signature_header: str | None, secret: str | None = None) -> bool:
    if not signature_header:
        return False
    settings = get_settings()
    raw_secret = (
        secret
        or (settings.MERCADOPAGO_WEBHOOK_SECRET or "").strip()
        or settings.WEBHOOK_SECRET
    )
    key = raw_secret.encode("utf-8")
    header_clean = signature_header.strip()

    if "v1=" in header_clean:
        ts_val = ""
        v1_vals: list[str] = []
        for part in header_clean.split(","):
            part = part.strip()
            if part.startswith("t="):
                ts_val = part[2:]
            elif part.startswith("v1="):
                v1_vals.append(part[3:])
        signed_payload = f"{ts_val}.".encode("utf-8") + raw_body if ts_val else raw_body
        expected_v1 = hmac.new(key, signed_payload, hashlib.sha256).hexdigest()
        expected_raw = hmac.new(key, raw_body, hashlib.sha256).hexdigest()
        return any(
            hmac.compare_digest(candidate, expected_v1)
            or hmac.compare_digest(candidate, expected_raw)
            for candidate in v1_vals
        )

    clean_hex = header_clean.removeprefix("sha256=")
    expected_hex = hmac.new(key, raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(clean_hex, expected_hex)


def get_tenant_context(
    session: Session = Depends(get_session),
    authorization: Optional[str] = Header(default=None),
    token: Optional[str] = Query(default=None),
) -> TenantContext:
    raw_token: str | None = None
    if authorization and authorization.lower().startswith("bearer "):
        raw_token = authorization.split(" ", 1)[1].strip()
    elif token:
        raw_token = token.strip()

    if not raw_token:
        tenant = ensure_default_tenant(session)
        return TenantContext(
            tenant_id=tenant.id,
            tenant_name=tenant.name,
            plan_tier=tenant.plan_tier,
            subscription_status=tenant.subscription_status,
            user_id=None,
            user_email=None,
            user_name=None,
            is_authenticated=False,
        )

    claims = decode_jwt(raw_token)
    tenant_id = str(claims.get("tenant_id") or "")
    tenant = session.get(Tenant, tenant_id)
    if tenant is None:
        raise HTTPException(status_code=401, detail="Tenant associado ao token não existe.")

    user_id = claims.get("sub")
    user_obj = session.get(UserAccount, int(user_id)) if user_id is not None else None
    return TenantContext(
        tenant_id=tenant.id,
        tenant_name=tenant.name,
        plan_tier=tenant.plan_tier,
        subscription_status=tenant.subscription_status,
        user_id=user_obj.id if user_obj else None,
        user_email=user_obj.email if user_obj else claims.get("email"),
        user_name=user_obj.full_name if user_obj else claims.get("name"),
        is_authenticated=True,
    )


def require_pro_plan(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
    settings = get_settings()
    if ctx.plan_tier != "PRO":
        pref_id, checkout_url = build_mercadopago_checkout(
            ctx.tenant_id, settings.PRO_PLAN_PRICE_CENTS
        )
        raise HTTPException(
            status_code=402,
            detail={
                "code": "PAYWALL_FREE_TIER_LIMIT",
                "message": (
                    "Exportação completa de lote XML TISS (loteRecursoGlosa) e Dossiê PDF/Minuta ANS "
                    "disponível no plano PRO. Conclua o upgrade via Mercado Pago (Pix Transparente ou Checkout Pro)."
                ),
                "tenant_id": ctx.tenant_id,
                "plan_tier": ctx.plan_tier,
                "upgrade_price_cents": settings.PRO_PLAN_PRICE_CENTS,
                "pix_copy_paste": build_pix_emv(ctx.tenant_id, settings.PRO_PLAN_PRICE_CENTS),
                "mercadopago_preference_id": pref_id,
                "checkout_url": checkout_url,
            },
        )
    return ctx
