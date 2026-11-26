from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class AuthRegisterRequest(BaseModel):
    email: str = Field(min_length=4, max_length=180)
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=180)
    company_name: str = Field(min_length=2, max_length=200)


class AuthLoginRequest(BaseModel):
    email: str = Field(min_length=4, max_length=180)
    password: str = Field(min_length=1, max_length=128)


class DemoLoginRequest(BaseModel):
    reset_to_free: bool = False


class AuthUserSummary(BaseModel):
    id: Optional[int] = None
    email: Optional[str] = None
    full_name: Optional[str] = None


class AuthTenantSummary(BaseModel):
    id: str
    name: str
    plan_tier: str
    subscription_status: str
    upgrade_price_cents: int


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: AuthUserSummary
    tenant: AuthTenantSummary


class AuthMeResponse(BaseModel):
    is_authenticated: bool
    user: AuthUserSummary
    tenant: AuthTenantSummary


class BillingCheckoutResponse(BaseModel):
    tenant_id: str
    plan_tier: str
    upgrade_price_cents: int
    txid: str
    pix_copy_paste: str
    stripe_session_id: str
    provider: str = "MERCADOPAGO"
    mercadopago_preference_id: str = ""
    checkout_url: str = ""
    pix_key: str = ""
    pix_expiration_minutes: int = 30


class DemoConfirmPaymentRequest(BaseModel):
    provider: Literal["PIX", "MERCADOPAGO", "STRIPE"] = "PIX"


class InsurerCreate(BaseModel):
    ans_code: str = Field(min_length=6, max_length=6)
    name: str = Field(min_length=2, max_length=160)
    cnpj: str = Field(min_length=11, max_length=18)
    appeal_deadline_days: int = Field(default=30, ge=1, le=365)


class InsurerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    cnpj: str | None = Field(default=None, min_length=11, max_length=18)
    appeal_deadline_days: int | None = Field(default=None, ge=1, le=365)


class InsurerRead(BaseModel):
    id: int
    ans_code: str
    name: str
    cnpj: str
    appeal_deadline_days: int
    created_at: datetime


class TussRuleCreate(BaseModel):
    tuss_code: str = Field(min_length=4, max_length=16)
    description: str = Field(min_length=2, max_length=255)
    agreed_unit_cents: int = Field(ge=0)


class TussRuleRead(BaseModel):
    id: int
    insurer_id: int
    tuss_code: str
    description: str
    agreed_unit_cents: int


class TussImportResult(BaseModel):
    insurer_id: int
    imported_count: int
    updated_count: int


class BillingUploadResponse(BaseModel):
    batch_id: int
    insurer_id: int
    insurer_name: str
    ans_code: str
    batch_number: str
    guide_type: str
    tiss_version: str = "4.01.00"
    guides_imported: int
    total_billed_cents: int
    encoding: str
    already_imported: bool


class ReturnUploadResponse(BaseModel):
    insurer_id: int
    insurer_name: str
    ans_code: str
    return_protocol: str
    statement_date: date
    deadline_date: date
    tiss_version: str = "4.01.00"
    matched_guides_count: int
    paid_full_count: int
    explicit_count: int
    omitted_guides_count: int
    tuss_underpayment_count: int
    new_glosas_created: int
    existing_glosas_skipped: int
    total_glosa_cents: int
    encoding: str


class SampleFileInfo(BaseModel):
    filename: str
    kind: Literal["BILLING_XML", "RETURN_XML", "TUSS_CSV"]
    encoding: str
    size_bytes: int
    description: str


class DashboardInsurerBreakdown(BaseModel):
    insurer_id: int
    ans_code: str
    name: str
    appeal_deadline_days: int
    total_billed_cents: int
    open_glosa_cents: int
    recovered_cents: int
    glosa_rate_bps: int
    omitted_guides_count: int
    open_glosa_count: int


class InsurerGlosaRankingItem(BaseModel):
    rank: int
    insurer_id: int
    ans_code: str
    name: str
    appeal_deadline_days: int
    total_billed_cents: int
    total_glosa_cents: int
    retained_cents: int
    recovered_cents: int
    loss_rate_bps: int
    avg_processing_days: int
    open_glosas_count: int
    omitted_guides_count: int


class DashboardTopReason(BaseModel):
    ans_glosa_code: str
    ans_glosa_description: str
    glosa_category: str
    items_count: int
    total_glosa_cents: int


class DashboardResponse(BaseModel):
    total_billed_cents: int
    total_open_glosa_cents: int
    total_in_appeal_cents: int
    total_recovered_cents: int
    urgent_7d_cents: int
    urgent_7d_count: int
    omitted_guides_count: int
    omitted_guides_cents: int
    global_glosa_rate_bps: int
    open_glosa_count: int
    insurer_breakdown: list[DashboardInsurerBreakdown]
    insurer_ranking: list[InsurerGlosaRankingItem]
    top_reasons: list[DashboardTopReason]


class GlosaItemRead(BaseModel):
    id: int
    insurer_id: int
    insurer_name: str
    insurer_ans_code: str
    guide_id: int
    billed_item_id: int | None
    provider_guide_number: str
    insurer_guide_number: str | None
    authorization_password: str | None
    beneficiary_name: str
    beneficiary_card: str
    execution_date: date
    tuss_code: str
    procedure_description: str
    batch_number: str
    return_protocol: str
    statement_date: date
    deadline_date: date
    days_remaining: int
    is_expired: bool
    priority_score: int
    glosa_category: str
    ans_glosa_code: str
    ans_glosa_description: str
    reversibility_tier: str
    billed_cents: int
    paid_cents: int
    glosa_cents: int
    custom_justification: str
    status: str
    appeal_batch_id: int | None


class GlosaUpdateRequest(BaseModel):
    custom_justification: str | None = Field(default=None, min_length=5)
    status: Literal["OPEN", "RECOVERED", "WRITTEN_OFF"] | None = None


class AppealCreateRequest(BaseModel):
    insurer_id: int
    glosa_ids: list[int] = Field(min_length=1)
    allow_expired: bool = False


class AppealBatchRead(BaseModel):
    id: int
    insurer_id: int
    insurer_name: str
    insurer_ans_code: str
    appeal_lot_number: int
    origin_protocol_number: str
    items_count: int
    total_appealed_cents: int
    tiss_epilogo_hash: str
    status: str
    created_at: datetime


class AppealStatusUpdateRequest(BaseModel):
    status: Literal["GENERATED", "SUBMITTED", "PARTIALLY_PAID", "PAID"]
    mark_glosas_recovered: bool = False


class SeedResponse(BaseModel):
    seeded: bool
    insurers_count: int
    tuss_rules_count: int
    glosas_open_count: int
    total_open_glosa_cents: int
