from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlmodel import Session, select

from app.config import get_settings
from app.db import get_session
from app.models.entities import HealthInsurer, TussPriceRule
from app.modules.saas_auth import TenantContext, get_tenant_context
from app.schemas.api import (
    InsurerCreate,
    InsurerRead,
    InsurerUpdate,
    TussImportResult,
    TussRuleCreate,
    TussRuleRead,
)
from app.seed import import_tuss_csv_bytes

router = APIRouter(prefix="/api/insurers", tags=["Insurers & TUSS"])


@router.get("", response_model=list[InsurerRead])
def list_insurers(
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> list[HealthInsurer]:
    return list(
        session.exec(
            select(HealthInsurer)
            .where(HealthInsurer.tenant_id == ctx.tenant_id)
            .order_by(HealthInsurer.name)
        ).all()
    )


@router.post("", response_model=InsurerRead, status_code=status.HTTP_201_CREATED)
def create_insurer(
    payload: InsurerCreate,
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> HealthInsurer:
    existing = session.exec(
        select(HealthInsurer).where(
            HealthInsurer.tenant_id == ctx.tenant_id,
            HealthInsurer.ans_code == payload.ans_code.strip(),
        )
    ).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Operadora com Registro ANS {payload.ans_code} já cadastrada.",
        )
    insurer = HealthInsurer(
        tenant_id=ctx.tenant_id,
        ans_code=payload.ans_code.strip(),
        name=payload.name.strip(),
        cnpj=payload.cnpj.strip(),
        appeal_deadline_days=payload.appeal_deadline_days,
    )
    session.add(insurer)
    session.commit()
    session.refresh(insurer)
    return insurer


@router.patch("/{insurer_id}", response_model=InsurerRead)
def update_insurer(
    insurer_id: int,
    payload: InsurerUpdate,
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> HealthInsurer:
    insurer = session.get(HealthInsurer, insurer_id)
    if insurer is None or insurer.tenant_id != ctx.tenant_id:
        raise HTTPException(status_code=404, detail="Operadora não encontrada.")
    if payload.name is not None:
        insurer.name = payload.name.strip()
    if payload.cnpj is not None:
        insurer.cnpj = payload.cnpj.strip()
    if payload.appeal_deadline_days is not None:
        insurer.appeal_deadline_days = payload.appeal_deadline_days
    session.add(insurer)
    session.commit()
    session.refresh(insurer)
    return insurer


@router.get("/{insurer_id}/tuss", response_model=list[TussRuleRead])
def list_tuss_rules(
    insurer_id: int,
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> list[TussPriceRule]:
    insurer = session.get(HealthInsurer, insurer_id)
    if insurer is None or insurer.tenant_id != ctx.tenant_id:
        raise HTTPException(status_code=404, detail="Operadora não encontrada.")
    return list(
        session.exec(
            select(TussPriceRule)
            .where(TussPriceRule.insurer_id == insurer_id)
            .order_by(TussPriceRule.tuss_code)
        ).all()
    )


@router.post("/{insurer_id}/tuss", response_model=TussRuleRead, status_code=201)
def upsert_tuss_rule(
    insurer_id: int,
    payload: TussRuleCreate,
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> TussPriceRule:
    insurer = session.get(HealthInsurer, insurer_id)
    if insurer is None or insurer.tenant_id != ctx.tenant_id:
        raise HTTPException(status_code=404, detail="Operadora não encontrada.")

    code = payload.tuss_code.strip()
    existing = session.exec(
        select(TussPriceRule).where(
            TussPriceRule.insurer_id == insurer_id,
            TussPriceRule.tuss_code == code,
        )
    ).first()
    if existing is not None:
        existing.description = payload.description.strip()
        existing.agreed_unit_cents = payload.agreed_unit_cents
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return existing

    rule = TussPriceRule(
        tenant_id=ctx.tenant_id,
        insurer_id=insurer_id,
        tuss_code=code,
        description=payload.description.strip(),
        agreed_unit_cents=payload.agreed_unit_cents,
    )
    session.add(rule)
    session.commit()
    session.refresh(rule)
    return rule


@router.post("/{insurer_id}/tuss/import", response_model=TussImportResult)
async def import_tuss_csv(
    insurer_id: int,
    file: UploadFile = File(...),
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> TussImportResult:
    insurer = session.get(HealthInsurer, insurer_id)
    if insurer is None or insurer.tenant_id != ctx.tenant_id:
        raise HTTPException(status_code=404, detail="Operadora não encontrada.")

    raw_bytes = await file.read()
    max_mb = get_settings().MAX_UPLOAD_MB
    if len(raw_bytes) > max_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"Arquivo CSV excede o limite máximo permitido de {max_mb} MB.",
        )
    try:
        imported, updated = import_tuss_csv_bytes(
            session, insurer_id, raw_bytes, tenant_id=ctx.tenant_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return TussImportResult(
        insurer_id=insurer_id,
        imported_count=imported,
        updated_count=updated,
    )
