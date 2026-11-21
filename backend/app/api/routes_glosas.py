from __future__ import annotations

import datetime as dt
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.config import get_settings
from app.db import get_session
from app.models.entities import (
    BilledGuide,
    BilledItem,
    BillingBatch,
    GlosaItem,
    HealthInsurer,
)
from app.modules.glosa_auditor.reconciler import compute_sla_metrics
from app.modules.saas_auth import TenantContext, get_tenant_context
from app.schemas.api import (
    DashboardInsurerBreakdown,
    DashboardResponse,
    DashboardTopReason,
    GlosaItemRead,
    GlosaUpdateRequest,
    InsurerGlosaRankingItem,
)

router = APIRouter(prefix="/api", tags=["Dashboard & Glosas"])


def compute_insurer_ranking(
    session: Session, tenant_id: str
) -> list[InsurerGlosaRankingItem]:
    """Compute ranked insurer leakage metrics (% loss, retained cents, avg processing days)."""
    insurers = list(
        session.exec(
            select(HealthInsurer).where(HealthInsurer.tenant_id == tenant_id)
        ).all()
    )
    batches = list(
        session.exec(
            select(BillingBatch).where(BillingBatch.tenant_id == tenant_id)
        ).all()
    )
    glosas = list(
        session.exec(
            select(GlosaItem).where(GlosaItem.tenant_id == tenant_id)
        ).all()
    )
    guides_by_id = {
        g.id: g
        for g in session.exec(
            select(BilledGuide).where(BilledGuide.tenant_id == tenant_id)
        ).all()
        if g.id is not None
    }

    billed_by_insurer: dict[int, int] = defaultdict(int)
    for b in batches:
        billed_by_insurer[b.insurer_id] += b.total_billed_cents

    total_glosa_by_insurer: dict[int, int] = defaultdict(int)
    retained_by_insurer: dict[int, int] = defaultdict(int)
    recovered_by_insurer: dict[int, int] = defaultdict(int)
    open_count_by_insurer: dict[int, int] = defaultdict(int)
    omitted_by_insurer: dict[int, int] = defaultdict(int)
    days_by_insurer: dict[int, list[int]] = defaultdict(list)

    for g in glosas:
        if g.status in ("OPEN", "IN_APPEAL_BATCH", "RECOVERED"):
            total_glosa_by_insurer[g.insurer_id] += g.glosa_cents
        if g.status in ("OPEN", "IN_APPEAL_BATCH"):
            retained_by_insurer[g.insurer_id] += g.glosa_cents
        if g.status == "OPEN":
            open_count_by_insurer[g.insurer_id] += 1
            if g.glosa_category == "OMITTED_GUIDE":
                omitted_by_insurer[g.insurer_id] += 1
        elif g.status == "RECOVERED":
            recovered_by_insurer[g.insurer_id] += g.glosa_cents

        guide = guides_by_id.get(g.guide_id)
        if guide is not None:
            delta_days = max(0, (g.statement_date - guide.execution_date).days)
            days_by_insurer[g.insurer_id].append(delta_days)

    raw_items: list[InsurerGlosaRankingItem] = []
    for ins in insurers:
        assert ins.id is not None
        billed = billed_by_insurer.get(ins.id, 0)
        tot_glosa = total_glosa_by_insurer.get(ins.id, 0)
        retained = retained_by_insurer.get(ins.id, 0)
        loss_bps = (tot_glosa * 10000) // billed if billed > 0 else 0
        samples = days_by_insurer.get(ins.id, [])
        avg_days = (
            (sum(samples) + len(samples) // 2) // len(samples)
            if samples
            else ins.appeal_deadline_days
        )
        raw_items.append(
            InsurerGlosaRankingItem(
                rank=0,
                insurer_id=ins.id,
                ans_code=ins.ans_code,
                name=ins.name,
                appeal_deadline_days=ins.appeal_deadline_days,
                total_billed_cents=billed,
                total_glosa_cents=tot_glosa,
                retained_cents=retained,
                recovered_cents=recovered_by_insurer.get(ins.id, 0),
                loss_rate_bps=loss_bps,
                avg_processing_days=avg_days,
                open_glosas_count=open_count_by_insurer.get(ins.id, 0),
                omitted_guides_count=omitted_by_insurer.get(ins.id, 0),
            )
        )

    raw_items.sort(key=lambda item: (-item.retained_cents, -item.loss_rate_bps, item.name))
    return [
        item.model_copy(update={"rank": idx + 1})
        for idx, item in enumerate(raw_items)
    ]


def _enrich_glosa_row(
    glosa: GlosaItem,
    insurer: HealthInsurer,
    guide: BilledGuide,
    billed_item: BilledItem | None,
    batch: BillingBatch | None,
    reference_date: dt.date,
) -> GlosaItemRead:
    assert glosa.id is not None
    days_remaining, is_expired, priority_score = compute_sla_metrics(
        glosa.deadline_date, glosa.glosa_cents, reference_date=reference_date
    )
    tuss_code = billed_item.tuss_code if billed_item else "GUIA_OMISSA"
    proc_desc = (
        billed_item.procedure_description
        if billed_item
        else "Guia completa omitida no demonstrativo"
    )
    return GlosaItemRead(
        id=glosa.id,
        insurer_id=glosa.insurer_id,
        insurer_name=insurer.name,
        insurer_ans_code=insurer.ans_code,
        guide_id=glosa.guide_id,
        billed_item_id=glosa.billed_item_id,
        provider_guide_number=guide.provider_guide_number,
        insurer_guide_number=guide.insurer_guide_number,
        authorization_password=guide.authorization_password,
        beneficiary_name=guide.beneficiary_name,
        beneficiary_card=guide.beneficiary_card,
        execution_date=guide.execution_date,
        tuss_code=tuss_code,
        procedure_description=proc_desc,
        batch_number=batch.batch_number if batch else "",
        return_protocol=glosa.return_protocol,
        statement_date=glosa.statement_date,
        deadline_date=glosa.deadline_date,
        days_remaining=days_remaining,
        is_expired=is_expired,
        priority_score=priority_score,
        glosa_category=glosa.glosa_category,
        ans_glosa_code=glosa.ans_glosa_code,
        ans_glosa_description=glosa.ans_glosa_description,
        reversibility_tier=glosa.reversibility_tier,
        billed_cents=glosa.billed_cents,
        paid_cents=glosa.paid_cents,
        glosa_cents=glosa.glosa_cents,
        custom_justification=glosa.custom_justification,
        status=glosa.status,
        appeal_batch_id=glosa.appeal_batch_id,
    )


@router.get("/insurers/ranking", response_model=list[InsurerGlosaRankingItem])
def get_insurer_glosa_ranking(
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> list[InsurerGlosaRankingItem]:
    return compute_insurer_ranking(session, ctx.tenant_id)


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> DashboardResponse:
    settings = get_settings()
    today = dt.date.today()
    insurers = list(
        session.exec(
            select(HealthInsurer).where(HealthInsurer.tenant_id == ctx.tenant_id)
        ).all()
    )
    batches = list(
        session.exec(
            select(BillingBatch).where(BillingBatch.tenant_id == ctx.tenant_id)
        ).all()
    )
    glosas = list(
        session.exec(
            select(GlosaItem).where(GlosaItem.tenant_id == ctx.tenant_id)
        ).all()
    )

    billed_by_insurer: dict[int, int] = defaultdict(int)
    for b in batches:
        billed_by_insurer[b.insurer_id] += b.total_billed_cents

    total_billed_cents = sum(b.total_billed_cents for b in batches)
    total_open_glosa_cents = 0
    total_in_appeal_cents = 0
    total_recovered_cents = 0
    urgent_7d_cents = 0
    urgent_7d_count = 0
    omitted_guides_count = 0
    omitted_guides_cents = 0
    open_glosa_count = 0
    active_leakage_cents = 0

    open_by_insurer: dict[int, int] = defaultdict(int)
    open_count_by_insurer: dict[int, int] = defaultdict(int)
    recovered_by_insurer: dict[int, int] = defaultdict(int)
    omitted_by_insurer: dict[int, int] = defaultdict(int)
    leakage_by_insurer: dict[int, int] = defaultdict(int)

    reason_totals: dict[tuple[str, str, str], list[int]] = {}

    for g in glosas:
        if g.status in ("OPEN", "IN_APPEAL_BATCH", "RECOVERED"):
            active_leakage_cents += g.glosa_cents
            leakage_by_insurer[g.insurer_id] += g.glosa_cents

        if g.status == "OPEN":
            open_glosa_count += 1
            total_open_glosa_cents += g.glosa_cents
            open_by_insurer[g.insurer_id] += g.glosa_cents
            open_count_by_insurer[g.insurer_id] += 1

            days_remaining, is_expired, _ = compute_sla_metrics(
                g.deadline_date, g.glosa_cents, reference_date=today
            )
            if not is_expired and days_remaining <= settings.SLA_URGENT_DAYS_THRESHOLD:
                urgent_7d_cents += g.glosa_cents
                urgent_7d_count += 1

            if g.glosa_category == "OMITTED_GUIDE":
                omitted_guides_count += 1
                omitted_guides_cents += g.glosa_cents
                omitted_by_insurer[g.insurer_id] += 1

            key = (g.ans_glosa_code, g.ans_glosa_description, g.glosa_category)
            bucket = reason_totals.setdefault(key, [0, 0])
            bucket[0] += 1
            bucket[1] += g.glosa_cents
        elif g.status == "IN_APPEAL_BATCH":
            total_in_appeal_cents += g.glosa_cents
        elif g.status == "RECOVERED":
            total_recovered_cents += g.glosa_cents
            recovered_by_insurer[g.insurer_id] += g.glosa_cents

    global_glosa_rate_bps = (
        (active_leakage_cents * 10000) // total_billed_cents
        if total_billed_cents > 0
        else 0
    )

    insurer_breakdown: list[DashboardInsurerBreakdown] = []
    for ins in insurers:
        assert ins.id is not None
        ins_billed = billed_by_insurer.get(ins.id, 0)
        ins_leakage = leakage_by_insurer.get(ins.id, 0)
        rate_bps = (ins_leakage * 10000) // ins_billed if ins_billed > 0 else 0
        insurer_breakdown.append(
            DashboardInsurerBreakdown(
                insurer_id=ins.id,
                ans_code=ins.ans_code,
                name=ins.name,
                appeal_deadline_days=ins.appeal_deadline_days,
                total_billed_cents=ins_billed,
                open_glosa_cents=open_by_insurer.get(ins.id, 0),
                recovered_cents=recovered_by_insurer.get(ins.id, 0),
                glosa_rate_bps=rate_bps,
                omitted_guides_count=omitted_by_insurer.get(ins.id, 0),
                open_glosa_count=open_count_by_insurer.get(ins.id, 0),
            )
        )
    insurer_breakdown.sort(key=lambda item: item.open_glosa_cents, reverse=True)

    top_reasons = [
        DashboardTopReason(
            ans_glosa_code=code,
            ans_glosa_description=desc,
            glosa_category=cat,
            items_count=counts[0],
            total_glosa_cents=counts[1],
        )
        for (code, desc, cat), counts in reason_totals.items()
    ]
    top_reasons.sort(key=lambda item: item.total_glosa_cents, reverse=True)
    top_reasons = top_reasons[:5]

    insurer_ranking = compute_insurer_ranking(session, ctx.tenant_id)

    return DashboardResponse(
        total_billed_cents=total_billed_cents,
        total_open_glosa_cents=total_open_glosa_cents,
        total_in_appeal_cents=total_in_appeal_cents,
        total_recovered_cents=total_recovered_cents,
        urgent_7d_cents=urgent_7d_cents,
        urgent_7d_count=urgent_7d_count,
        omitted_guides_count=omitted_guides_count,
        omitted_guides_cents=omitted_guides_cents,
        global_glosa_rate_bps=global_glosa_rate_bps,
        open_glosa_count=open_glosa_count,
        insurer_breakdown=insurer_breakdown,
        insurer_ranking=insurer_ranking,
        top_reasons=top_reasons,
    )


@router.get("/glosas", response_model=list[GlosaItemRead])
def list_glosas(
    insurer_id: int | None = Query(default=None),
    glosa_category: str | None = Query(default=None),
    reversibility_tier: str | None = Query(default=None),
    status_filter: str | None = Query(default="OPEN", alias="status"),
    sla_bucket: str | None = Query(default=None),
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> list[GlosaItemRead]:
    stmt = select(GlosaItem).where(GlosaItem.tenant_id == ctx.tenant_id)
    if insurer_id is not None:
        stmt = stmt.where(GlosaItem.insurer_id == insurer_id)
    if glosa_category:
        stmt = stmt.where(GlosaItem.glosa_category == glosa_category)
    if reversibility_tier:
        stmt = stmt.where(GlosaItem.reversibility_tier == reversibility_tier)
    if status_filter and status_filter != "ALL":
        stmt = stmt.where(GlosaItem.status == status_filter)

    glosas = list(session.exec(stmt).all())
    if not glosas:
        return []

    insurers = {
        ins.id: ins
        for ins in session.exec(
            select(HealthInsurer).where(HealthInsurer.tenant_id == ctx.tenant_id)
        ).all()
        if ins.id is not None
    }
    guides = {
        g.id: g
        for g in session.exec(
            select(BilledGuide).where(BilledGuide.tenant_id == ctx.tenant_id)
        ).all()
        if g.id is not None
    }
    guide_ids = set(guides.keys())
    items = (
        {
            it.id: it
            for it in session.exec(
                select(BilledItem).where(BilledItem.guide_id.in_(guide_ids))  # type: ignore[attr-defined]
            ).all()
            if it.id is not None
        }
        if guide_ids
        else {}
    )
    batches = {
        b.id: b
        for b in session.exec(
            select(BillingBatch).where(BillingBatch.tenant_id == ctx.tenant_id)
        ).all()
        if b.id is not None
    }

    settings = get_settings()
    today = dt.date.today()
    enriched: list[GlosaItemRead] = []
    for g in glosas:
        ins = insurers.get(g.insurer_id)
        guide = guides.get(g.guide_id)
        if ins is None or guide is None:
            continue
        billed_item = items.get(g.billed_item_id) if g.billed_item_id else None
        batch = batches.get(guide.batch_id)
        row = _enrich_glosa_row(g, ins, guide, billed_item, batch, reference_date=today)

        if sla_bucket == "CRITICAL" and (
            row.is_expired or row.days_remaining > settings.SLA_CRITICAL_DAYS_THRESHOLD
        ):
            continue
        if sla_bucket == "WARNING" and (
            row.is_expired
            or row.days_remaining <= settings.SLA_CRITICAL_DAYS_THRESHOLD
            or row.days_remaining > settings.SLA_WARNING_DAYS_THRESHOLD
        ):
            continue
        if sla_bucket == "ON_TIME" and (
            row.is_expired or row.days_remaining <= settings.SLA_WARNING_DAYS_THRESHOLD
        ):
            continue
        if sla_bucket == "EXPIRED" and not row.is_expired:
            continue

        enriched.append(row)

    enriched.sort(
        key=lambda r: (
            0 if not r.is_expired else 1,
            -r.priority_score,
            -r.glosa_cents,
            r.id,
        )
    )
    return enriched


@router.patch("/glosas/{glosa_id}", response_model=GlosaItemRead)
def update_glosa(
    glosa_id: int,
    payload: GlosaUpdateRequest,
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> GlosaItemRead:
    glosa = session.get(GlosaItem, glosa_id)
    if glosa is None or glosa.tenant_id != ctx.tenant_id:
        raise HTTPException(status_code=404, detail="Item de glosa não encontrado.")

    if payload.custom_justification is not None:
        glosa.custom_justification = payload.custom_justification.strip()
    if payload.status is not None:
        if glosa.status == "IN_APPEAL_BATCH" and payload.status == "OPEN":
            raise HTTPException(
                status_code=400,
                detail="Item já vinculado a um lote de recurso.",
            )
        glosa.status = payload.status

    session.add(glosa)
    session.commit()
    session.refresh(glosa)

    ins = session.get(HealthInsurer, glosa.insurer_id)
    guide = session.get(BilledGuide, glosa.guide_id)
    assert ins is not None and guide is not None
    billed_item = (
        session.get(BilledItem, glosa.billed_item_id)
        if glosa.billed_item_id
        else None
    )
    batch = session.get(BillingBatch, guide.batch_id)
    return _enrich_glosa_row(
        glosa, ins, guide, billed_item, batch, reference_date=dt.date.today()
    )
