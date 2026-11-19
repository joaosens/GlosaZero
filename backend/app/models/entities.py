from __future__ import annotations

from datetime import date, datetime, timezone
from sqlalchemy import BigInteger, Column, Text, UniqueConstraint
from sqlmodel import Field, SQLModel


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Tenant(SQLModel, table=True):
    __tablename__ = "tenant"

    id: str = Field(primary_key=True, max_length=64)
    name: str = Field(max_length=200)
    plan_tier: str = Field(default="FREE", max_length=16, index=True)
    subscription_status: str = Field(default="TRIAL_FREE", max_length=32)
    billing_provider: str | None = Field(default=None, max_length=32)
    external_payment_ref: str | None = Field(default=None, max_length=128)
    unlocked_at: datetime | None = Field(default=None)
    created_at: datetime = Field(default_factory=_utc_now)


class UserAccount(SQLModel, table=True):
    __tablename__ = "useraccount"

    id: int | None = Field(default=None, primary_key=True)
    tenant_id: str = Field(foreign_key="tenant.id", index=True, max_length=64)
    email: str = Field(max_length=180, unique=True, index=True)
    full_name: str = Field(max_length=180)
    password_hash: str = Field(max_length=255)
    role: str = Field(default="ADMIN", max_length=32)
    created_at: datetime = Field(default_factory=_utc_now)


class PaymentWebhookEvent(SQLModel, table=True):
    __tablename__ = "paymentwebhookevent"

    id: int | None = Field(default=None, primary_key=True)
    event_id: str = Field(max_length=128, unique=True, index=True)
    provider: str = Field(max_length=24, index=True)
    tenant_id: str = Field(foreign_key="tenant.id", index=True, max_length=64)
    amount_cents: int = Field(sa_type=BigInteger)
    status: str = Field(default="PAID", max_length=32)
    payload_json: str = Field(default="{}", sa_column=Column(Text, nullable=False))
    processed_at: datetime = Field(default_factory=_utc_now)


class HealthInsurer(SQLModel, table=True):
    __tablename__ = "healthinsurer"
    __table_args__ = (
        UniqueConstraint("tenant_id", "ans_code", name="uq_healthinsurer_tenant_ans"),
    )

    id: int | None = Field(default=None, primary_key=True)
    tenant_id: str = Field(default="default", index=True, max_length=64)
    ans_code: str = Field(max_length=6, index=True)
    name: str = Field(max_length=160)
    cnpj: str = Field(max_length=18)
    appeal_deadline_days: int = Field(default=30)
    created_at: datetime = Field(default_factory=_utc_now)


class TussPriceRule(SQLModel, table=True):
    __tablename__ = "tusspricerule"
    __table_args__ = (
        UniqueConstraint("insurer_id", "tuss_code", name="uq_tuss_insurer_code"),
    )

    id: int | None = Field(default=None, primary_key=True)
    tenant_id: str = Field(default="default", index=True, max_length=64)
    insurer_id: int = Field(foreign_key="healthinsurer.id", index=True)
    tuss_code: str = Field(max_length=16, index=True)
    description: str = Field(max_length=255)
    agreed_unit_cents: int = Field(sa_type=BigInteger)


class BillingBatch(SQLModel, table=True):
    __tablename__ = "billingbatch"
    __table_args__ = (
        UniqueConstraint("insurer_id", "xml_sha256", name="uq_billing_batch_sha256"),
    )

    id: int | None = Field(default=None, primary_key=True)
    tenant_id: str = Field(default="default", index=True, max_length=64)
    insurer_id: int = Field(foreign_key="healthinsurer.id", index=True)
    batch_number: str = Field(max_length=64, index=True)
    protocol_number: str | None = Field(default=None, max_length=64)
    guide_type: str = Field(max_length=20)
    tiss_version: str = Field(default="4.01.00", max_length=16)
    sent_date: date
    total_billed_cents: int = Field(sa_type=BigInteger)
    guides_count: int
    xml_sha256: str = Field(max_length=64, index=True)


class BilledGuide(SQLModel, table=True):
    __tablename__ = "billedguide"
    __table_args__ = (
        UniqueConstraint(
            "insurer_id", "provider_guide_number", name="uq_billed_guide_insurer_num"
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    tenant_id: str = Field(default="default", index=True, max_length=64)
    insurer_id: int = Field(foreign_key="healthinsurer.id", index=True)
    batch_id: int = Field(foreign_key="billingbatch.id", index=True)
    provider_guide_number: str = Field(max_length=64, index=True)
    insurer_guide_number: str | None = Field(default=None, max_length=64)
    authorization_password: str | None = Field(default=None, max_length=64)
    beneficiary_card: str = Field(max_length=64)
    beneficiary_name: str = Field(max_length=160)
    execution_date: date
    total_billed_cents: int = Field(sa_type=BigInteger)
    reconciliation_status: str = Field(default="PENDING_RETURN", max_length=32)


class BilledItem(SQLModel, table=True):
    __tablename__ = "billeditem"

    id: int | None = Field(default=None, primary_key=True)
    guide_id: int = Field(foreign_key="billedguide.id", index=True)
    sequence_number: int
    tuss_code: str = Field(max_length=16, index=True)
    procedure_description: str = Field(max_length=255)
    quantity: int
    unit_billed_cents: int = Field(sa_type=BigInteger)
    total_billed_cents: int = Field(sa_type=BigInteger)


class AppealBatch(SQLModel, table=True):
    __tablename__ = "appealbatch"

    id: int | None = Field(default=None, primary_key=True)
    tenant_id: str = Field(default="default", index=True, max_length=64)
    insurer_id: int = Field(foreign_key="healthinsurer.id", index=True)
    appeal_lot_number: int
    origin_protocol_number: str = Field(max_length=64)
    items_count: int
    total_appealed_cents: int = Field(sa_type=BigInteger)
    tiss_epilogo_hash: str = Field(max_length=32)
    status: str = Field(default="GENERATED", max_length=32)
    created_at: datetime = Field(default_factory=_utc_now)


class GlosaItem(SQLModel, table=True):
    __tablename__ = "glosaitem"
    __table_args__ = (
        UniqueConstraint(
            "guide_id",
            "billed_item_id",
            "glosa_category",
            "ans_glosa_code",
            name="uq_glosa_idempotency",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    tenant_id: str = Field(default="default", index=True, max_length=64)
    insurer_id: int = Field(foreign_key="healthinsurer.id", index=True)
    guide_id: int = Field(foreign_key="billedguide.id", index=True)
    billed_item_id: int | None = Field(
        default=None, foreign_key="billeditem.id", index=True
    )
    return_protocol: str = Field(max_length=64, index=True)
    statement_date: date
    deadline_date: date
    glosa_category: str = Field(max_length=32)
    ans_glosa_code: str = Field(max_length=16, index=True)
    ans_glosa_description: str = Field(max_length=255)
    reversibility_tier: str = Field(max_length=16)
    billed_cents: int = Field(sa_type=BigInteger)
    paid_cents: int = Field(sa_type=BigInteger)
    glosa_cents: int = Field(sa_type=BigInteger)
    custom_justification: str
    status: str = Field(default="OPEN", max_length=32, index=True)
    appeal_batch_id: int | None = Field(
        default=None, foreign_key="appealbatch.id", index=True
    )
