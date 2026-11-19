from __future__ import annotations

import datetime as dt
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlmodel import Session, select

from app.config import get_settings
from app.db import get_session
from app.models.entities import (
    AppealBatch,
    BilledGuide,
    BilledItem,
    GlosaItem,
    HealthInsurer,
)
from app.modules.glosa_auditor.reconciler import compute_sla_metrics
from app.modules.saas_auth import TenantContext, get_tenant_context, require_pro_plan
from app.modules.tiss_appeal_builder.pdf_exporter import build_appeal_pdf_bytes
from app.modules.tiss_appeal_builder.xml_exporter import build_appeal_xml_bytes
from app.schemas.api import (
    AppealBatchRead,
    AppealCreateRequest,
    AppealStatusUpdateRequest,
)

router = APIRouter(prefix="/api/appeals", tags=["Appeals & TISS Export"])


def _load_appeal_context(
    session: Session, appeal_id: int, tenant_id: str
) -> tuple[
    AppealBatch,
    HealthInsurer,
    list[tuple[GlosaItem, BilledGuide, BilledItem | None]],
]:
    appeal = session.get(AppealBatch, appeal_id)
    if appeal is None or appeal.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Lote de recurso não encontrado.")
    insurer = session.get(HealthInsurer, appeal.insurer_id)
    if insurer is None:
        raise HTTPException(status_code=404, detail="Operadora não encontrada.")

    glosas = list(
        session.exec(
            select(GlosaItem)
            .where(GlosaItem.appeal_batch_id == appeal_id)
            .order_by(GlosaItem.id)
        ).all()
    )
    rows: list[tuple[GlosaItem, BilledGuide, BilledItem | None]] = []
    for g in glosas:
        guide = session.get(BilledGuide, g.guide_id)
        if guide is None:
            continue
        billed_item = (
            session.get(BilledItem, g.billed_item_id) if g.billed_item_id else None
        )
        rows.append((g, guide, billed_item))
    return appeal, insurer, rows


def _to_appeal_read(appeal: AppealBatch, insurer: HealthInsurer) -> AppealBatchRead:
    assert appeal.id is not None
    return AppealBatchRead(
        id=appeal.id,
        insurer_id=appeal.insurer_id,
        insurer_name=insurer.name,
        insurer_ans_code=insurer.ans_code,
        appeal_lot_number=appeal.appeal_lot_number,
        origin_protocol_number=appeal.origin_protocol_number,
        items_count=appeal.items_count,
        total_appealed_cents=appeal.total_appealed_cents,
        tiss_epilogo_hash=appeal.tiss_epilogo_hash,
        status=appeal.status,
        created_at=appeal.created_at,
    )


@router.get("", response_model=list[AppealBatchRead])
def list_appeals(
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> list[AppealBatchRead]:
    appeals = list(
        session.exec(
            select(AppealBatch)
            .where(AppealBatch.tenant_id == ctx.tenant_id)
            .order_by(AppealBatch.id.desc())
        ).all()
    )
    insurers = {
        ins.id: ins
        for ins in session.exec(
            select(HealthInsurer).where(HealthInsurer.tenant_id == ctx.tenant_id)
        ).all()
        if ins.id is not None
    }
    result: list[AppealBatchRead] = []
    for appeal in appeals:
        ins = insurers.get(appeal.insurer_id)
        if ins is not None:
            result.append(_to_appeal_read(appeal, ins))
    return result


@router.post("", response_model=AppealBatchRead, status_code=status.HTTP_201_CREATED)
def create_appeal_batch(
    payload: AppealCreateRequest,
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> AppealBatchRead:
    insurer = session.get(HealthInsurer, payload.insurer_id)
    if insurer is None or insurer.tenant_id != ctx.tenant_id:
        raise HTTPException(status_code=404, detail="Operadora não encontrada.")

    unique_ids = list(dict.fromkeys(payload.glosa_ids))
    glosas = list(
        session.exec(
            select(GlosaItem).where(
                GlosaItem.tenant_id == ctx.tenant_id,
                GlosaItem.id.in_(unique_ids),  # type: ignore[union-attr]
            )
        ).all()
    )
    if len(glosas) != len(unique_ids):
        raise HTTPException(
            status_code=404,
            detail="Um ou mais itens de glosa informados não existem.",
        )

    today = dt.date.today()
    for g in glosas:
        if g.insurer_id != payload.insurer_id:
            raise HTTPException(
                status_code=400,
                detail="Todos os itens do lote de recurso devem pertencer à mesma operadora.",
            )
        if g.status != "OPEN":
            raise HTTPException(
                status_code=400,
                detail=f"Item de glosa #{g.id} não está com status OPEN (atual: {g.status}).",
            )
        _, is_expired, _ = compute_sla_metrics(
            g.deadline_date, g.glosa_cents, reference_date=today
        )
        if is_expired and not payload.allow_expired:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Item de glosa #{g.id} está com prazo prescrito (EXPIRED_DEADLINE). "
                    "Confirme explicitamente allow_expired=true para incluí-lo."
                ),
            )

    max_lot = session.exec(select(func.max(AppealBatch.appeal_lot_number))).one()
    next_lot_number = int(max_lot or 1000) + 1

    origin_protocol = glosas[0].return_protocol
    total_appealed_cents = sum(g.glosa_cents for g in glosas)

    appeal = AppealBatch(
        tenant_id=ctx.tenant_id,
        insurer_id=payload.insurer_id,
        appeal_lot_number=next_lot_number,
        origin_protocol_number=origin_protocol,
        items_count=len(glosas),
        total_appealed_cents=total_appealed_cents,
        tiss_epilogo_hash="0" * 32,
        status="GENERATED",
    )
    session.add(appeal)
    session.flush()
    assert appeal.id is not None

    rows: list[tuple[GlosaItem, BilledGuide, BilledItem | None]] = []
    for g in sorted(glosas, key=lambda item: item.id or 0):
        g.status = "IN_APPEAL_BATCH"
        g.appeal_batch_id = appeal.id
        session.add(g)
        guide = session.get(BilledGuide, g.guide_id)
        if guide is None:
            raise HTTPException(
                status_code=500, detail=f"Guia #{g.guide_id} não encontrada."
            )
        billed_item = (
            session.get(BilledItem, g.billed_item_id) if g.billed_item_id else None
        )
        rows.append((g, guide, billed_item))

    settings = get_settings()
    _, tiss_hash = build_appeal_xml_bytes(
        appeal_batch=appeal,
        insurer=insurer,
        items=rows,
        settings=settings,
    )
    appeal.tiss_epilogo_hash = tiss_hash
    session.add(appeal)
    session.commit()
    session.refresh(appeal)
    return _to_appeal_read(appeal, insurer)


@router.patch("/{appeal_id}/status", response_model=AppealBatchRead)
def update_appeal_status(
    appeal_id: int,
    payload: AppealStatusUpdateRequest,
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> AppealBatchRead:
    appeal = session.get(AppealBatch, appeal_id)
    if appeal is None or appeal.tenant_id != ctx.tenant_id:
        raise HTTPException(status_code=404, detail="Lote de recurso não encontrado.")
    insurer = session.get(HealthInsurer, appeal.insurer_id)
    assert insurer is not None

    appeal.status = payload.status
    session.add(appeal)

    if payload.mark_glosas_recovered or payload.status == "PAID":
        linked_glosas = session.exec(
            select(GlosaItem).where(GlosaItem.appeal_batch_id == appeal_id)
        ).all()
        for g in linked_glosas:
            g.status = "RECOVERED"
            session.add(g)

    session.commit()
    session.refresh(appeal)
    return _to_appeal_read(appeal, insurer)


@router.get("/{appeal_id}/xml")
def download_appeal_xml(
    appeal_id: int,
    tiss_version: Literal["3.05.00", "4.01.00"] = Query(default="4.01.00"),
    ctx: TenantContext = Depends(require_pro_plan),
    session: Session = Depends(get_session),
) -> Response:
    appeal, insurer, rows = _load_appeal_context(session, appeal_id, ctx.tenant_id)
    settings = get_settings()
    xml_bytes, tiss_hash = build_appeal_xml_bytes(
        appeal_batch=appeal,
        insurer=insurer,
        items=rows,
        settings=settings,
        tiss_version=tiss_version,
    )
    if tiss_version == "4.01.00" and appeal.tiss_epilogo_hash != tiss_hash:
        appeal.tiss_epilogo_hash = tiss_hash
        session.add(appeal)
        session.commit()

    suffix = "_v305" if tiss_version == "3.05.00" else ""
    filename = f"loteRecursoGlosa_{appeal.appeal_lot_number}{suffix}.xml"
    return Response(
        content=xml_bytes,
        media_type="application/xml; charset=iso-8859-1",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{appeal_id}/pdf")
def download_appeal_pdf(
    appeal_id: int,
    mode: Literal["full", "ans_notice"] = Query(default="full"),
    ctx: TenantContext = Depends(require_pro_plan),
    session: Session = Depends(get_session),
) -> Response:
    appeal, insurer, rows = _load_appeal_context(session, appeal_id, ctx.tenant_id)
    settings = get_settings()
    pdf_bytes = build_appeal_pdf_bytes(
        appeal_batch=appeal,
        insurer=insurer,
        items=rows,
        settings=settings,
        mode=mode,
    )
    prefix = "minutaCobrancaANS" if mode == "ans_notice" else "espelhoRecursoGlosa"
    filename = f"{prefix}_{appeal.appeal_lot_number}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
