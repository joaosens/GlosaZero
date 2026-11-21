from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from sqlmodel import Session, select

from app.config import get_settings
from app.models.entities import (
    BilledGuide,
    BilledItem,
    BillingBatch,
    GlosaItem,
    HealthInsurer,
    TussPriceRule,
)
from app.modules.ans_catalog.table38_rules import build_justification
from app.modules.tiss_ingestor.parser_envio import ParsedBillingBatch
from app.modules.tiss_ingestor.parser_retorno import (
    ParsedGlosaReason,
    ParsedReturnDemonstrativo,
)

UNDERPAYMENT_TOLERANCE_CENTS = 2


@dataclass(frozen=True)
class BillingIngestResult:
    batch_id: int
    insurer_id: int
    batch_number: str
    guide_type: str
    guides_imported: int
    total_billed_cents: int
    already_imported: bool


@dataclass(frozen=True)
class ReconciliationSummary:
    insurer_id: int
    return_protocol: str
    statement_date: dt.date
    deadline_date: dt.date
    matched_guides_count: int
    paid_full_count: int
    explicit_count: int
    omitted_guides_count: int
    tuss_underpayment_count: int
    new_glosas_created: int
    existing_glosas_skipped: int
    total_glosa_cents: int


def compute_sla_metrics(
    deadline_date: dt.date,
    glosa_cents: int,
    reference_date: dt.date | None = None,
) -> tuple[int, bool, int]:
    """Return (days_remaining, is_expired, priority_score) using pure integer math."""
    today = reference_date or dt.date.today()
    days_remaining = (deadline_date - today).days
    is_expired = days_remaining < 0
    if is_expired:
        return days_remaining, True, 0
    priority_score = glosa_cents // max(1, days_remaining)
    return days_remaining, False, priority_score


def ingest_billing_batch(
    session: Session,
    parsed: ParsedBillingBatch,
    tenant_id: str = "default",
) -> BillingIngestResult:
    insurer = session.exec(
        select(HealthInsurer).where(
            HealthInsurer.tenant_id == tenant_id,
            HealthInsurer.ans_code == parsed.ans_code,
        )
    ).first()
    if insurer is None or insurer.id is None:
        raise ValueError(
            f"Operadora com Registro ANS {parsed.ans_code} não cadastrada. "
            "Cadastre a operadora antes de importar o lote."
        )

    existing_batch = session.exec(
        select(BillingBatch).where(
            BillingBatch.insurer_id == insurer.id,
            BillingBatch.xml_sha256 == parsed.xml_sha256,
        )
    ).first()
    if existing_batch is not None and existing_batch.id is not None:
        return BillingIngestResult(
            batch_id=existing_batch.id,
            insurer_id=insurer.id,
            batch_number=existing_batch.batch_number,
            guide_type=existing_batch.guide_type,
            guides_imported=existing_batch.guides_count,
            total_billed_cents=existing_batch.total_billed_cents,
            already_imported=True,
        )

    batch = BillingBatch(
        tenant_id=tenant_id,
        insurer_id=insurer.id,
        batch_number=parsed.batch_number,
        protocol_number=parsed.protocol_number,
        guide_type=parsed.guide_type,
        tiss_version=parsed.tiss_version,
        sent_date=parsed.sent_date,
        total_billed_cents=parsed.total_billed_cents,
        guides_count=len(parsed.guides),
        xml_sha256=parsed.xml_sha256,
    )
    session.add(batch)
    session.flush()
    assert batch.id is not None

    imported_guides = 0
    for g in parsed.guides:
        existing_guide = session.exec(
            select(BilledGuide).where(
                BilledGuide.insurer_id == insurer.id,
                BilledGuide.provider_guide_number == g.provider_guide_number,
            )
        ).first()
        if existing_guide is not None:
            continue

        guide = BilledGuide(
            tenant_id=tenant_id,
            insurer_id=insurer.id,
            batch_id=batch.id,
            provider_guide_number=g.provider_guide_number,
            insurer_guide_number=g.insurer_guide_number,
            authorization_password=g.authorization_password,
            beneficiary_card=g.beneficiary_card,
            beneficiary_name=g.beneficiary_name,
            execution_date=g.execution_date,
            total_billed_cents=g.total_billed_cents,
            reconciliation_status="PENDING_RETURN",
        )
        session.add(guide)
        session.flush()
        assert guide.id is not None
        imported_guides += 1

        for item in g.items:
            session.add(
                BilledItem(
                    guide_id=guide.id,
                    sequence_number=item.sequence_number,
                    tuss_code=item.tuss_code,
                    procedure_description=item.procedure_description,
                    quantity=item.quantity,
                    unit_billed_cents=item.unit_billed_cents,
                    total_billed_cents=item.total_billed_cents,
                )
            )

    session.commit()
    return BillingIngestResult(
        batch_id=batch.id,
        insurer_id=insurer.id,
        batch_number=batch.batch_number,
        guide_type=batch.guide_type,
        guides_imported=imported_guides,
        total_billed_cents=batch.total_billed_cents,
        already_imported=False,
    )


def _match_billed_item(
    billed_items: list[BilledItem],
    sequence_number: int,
    tuss_code: str,
    used_item_ids: set[int] | None = None,
) -> BilledItem | None:
    """Match return item to billed item deterministically, preventing multi-item collisions."""
    used = used_item_ids if used_item_ids is not None else set()
    for item in billed_items:
        if item.id not in used and item.sequence_number == sequence_number and item.tuss_code == tuss_code:
            return item
    for item in billed_items:
        if item.id not in used and item.tuss_code == tuss_code:
            return item
    for item in billed_items:
        if item.id not in used and item.sequence_number == sequence_number:
            return item
    for item in billed_items:
        if item.id not in used:
            return item
    return billed_items[0] if billed_items else None


def _glosa_exists(
    session: Session,
    *,
    guide_id: int,
    billed_item_id: int | None,
    glosa_category: str,
    ans_glosa_code: str,
) -> GlosaItem | None:
    stmt = select(GlosaItem).where(
        GlosaItem.guide_id == guide_id,
        GlosaItem.glosa_category == glosa_category,
        GlosaItem.ans_glosa_code == ans_glosa_code,
    )
    if billed_item_id is None:
        stmt = stmt.where(GlosaItem.billed_item_id.is_(None))  # type: ignore[union-attr]
    else:
        stmt = stmt.where(GlosaItem.billed_item_id == billed_item_id)
    return session.exec(stmt).first()


def reconcile_return_demonstrativo(
    session: Session,
    parsed: ParsedReturnDemonstrativo,
    tenant_id: str = "default",
) -> ReconciliationSummary:
    insurer = session.exec(
        select(HealthInsurer).where(
            HealthInsurer.tenant_id == tenant_id,
            HealthInsurer.ans_code == parsed.ans_code,
        )
    ).first()
    if insurer is None or insurer.id is None:
        raise ValueError(
            f"Operadora com Registro ANS {parsed.ans_code} não cadastrada. "
            "Cadastre a operadora antes de conciliar o demonstrativo."
        )

    deadline_date = parsed.statement_date + dt.timedelta(
        days=insurer.appeal_deadline_days
    )
    tolerance_cents = get_settings().UNDERPAYMENT_TOLERANCE_CENTS

    tuss_rules = session.exec(
        select(TussPriceRule).where(TussPriceRule.insurer_id == insurer.id)
    ).all()
    tuss_price_map = {rule.tuss_code: rule.agreed_unit_cents for rule in tuss_rules}

    matched_batch_ids: set[int] = set()
    returned_guide_numbers: set[str] = set()

    matched_guides_count = 0
    paid_full_count = 0
    explicit_count = 0
    omitted_guides_count = 0
    tuss_underpayment_count = 0
    new_glosas_created = 0
    existing_glosas_skipped = 0
    total_glosa_cents = 0

    batch_cache: dict[int, BillingBatch] = {}

    for ret_guide in parsed.guides:
        returned_guide_numbers.add(ret_guide.provider_guide_number)
        guide = session.exec(
            select(BilledGuide).where(
                BilledGuide.insurer_id == insurer.id,
                BilledGuide.provider_guide_number == ret_guide.provider_guide_number,
            )
        ).first()
        if guide is None or guide.id is None:
            continue

        matched_guides_count += 1
        matched_batch_ids.add(guide.batch_id)
        if not guide.insurer_guide_number and ret_guide.insurer_guide_number:
            guide.insurer_guide_number = ret_guide.insurer_guide_number

        batch = batch_cache.get(guide.batch_id)
        if batch is None:
            batch = session.get(BillingBatch, guide.batch_id)
            if batch is not None:
                batch_cache[guide.batch_id] = batch

        numero_lote = batch.batch_number if batch else (ret_guide.batch_number or "")
        data_envio_lote = batch.sent_date.isoformat() if batch else ""

        billed_items = list(
            session.exec(
                select(BilledItem).where(BilledItem.guide_id == guide.id)
            ).all()
        )
        used_item_ids: set[int] = set()

        guide_has_glosa = False
        for ret_item in ret_guide.items:
            billed_item = _match_billed_item(
                billed_items,
                ret_item.sequence_number,
                ret_item.tuss_code,
                used_item_ids=used_item_ids,
            )
            if billed_item is not None and billed_item.id is not None:
                used_item_ids.add(billed_item.id)

            qty = billed_item.quantity if billed_item else ret_item.quantity
            billed_cents = (
                billed_item.total_billed_cents
                if billed_item
                else ret_item.informed_cents
            )
            unit_tuss_cents = tuss_price_map.get(
                ret_item.tuss_code,
                billed_item.unit_billed_cents if billed_item else 0,
            )
            agreed_total_cents = qty * unit_tuss_cents
            paid_cents = ret_item.paid_cents

            has_explicit = bool(ret_item.reasons) or ret_item.declared_glosa_cents > 0
            if has_explicit:
                glosa_cents = max(0, billed_cents - paid_cents)
                if glosa_cents <= 0:
                    continue
                guide_has_glosa = True
                explicit_count += 1
                total_glosa_cents += glosa_cents

                reason = (
                    ret_item.reasons[0]
                    if ret_item.reasons
                    else ParsedGlosaReason(code="3099", description="")
                )
                billed_item_id = billed_item.id if billed_item else None
                existing = _glosa_exists(
                    session,
                    guide_id=guide.id,
                    billed_item_id=billed_item_id,
                    glosa_category="EXPLICIT_ANS_CODE",
                    ans_glosa_code=reason.code,
                )
                if existing is not None:
                    existing_glosas_skipped += 1
                    continue

                rule, justification = build_justification(
                    ans_glosa_code=reason.code,
                    numero_guia=guide.provider_guide_number,
                    senha_autorizacao=guide.authorization_password,
                    codigo_tuss=ret_item.tuss_code,
                    data_execucao=guide.execution_date.isoformat(),
                    billed_cents=billed_cents,
                    agreed_cents=agreed_total_cents or billed_cents,
                    paid_cents=paid_cents,
                    glosa_cents=glosa_cents,
                    numero_lote=numero_lote,
                    protocolo_retorno=parsed.return_protocol,
                    data_envio_lote=data_envio_lote,
                    fallback_description=reason.description,
                )
                if len(ret_item.reasons) > 1:
                    extra_codes = ", ".join(
                        f"{r.code} ({r.description or 'ANS'})"
                        for r in ret_item.reasons[1:]
                    )
                    justification = f"{justification} Motivos complementares no demonstrativo: {extra_codes}."

                session.add(
                    GlosaItem(
                        tenant_id=tenant_id,
                        insurer_id=insurer.id,
                        guide_id=guide.id,
                        billed_item_id=billed_item_id,
                        return_protocol=parsed.return_protocol,
                        statement_date=parsed.statement_date,
                        deadline_date=deadline_date,
                        glosa_category="EXPLICIT_ANS_CODE",
                        ans_glosa_code=rule.code,
                        ans_glosa_description=rule.description,
                        reversibility_tier=rule.reversibility_tier,
                        billed_cents=billed_cents,
                        paid_cents=paid_cents,
                        glosa_cents=glosa_cents,
                        custom_justification=justification,
                        status="OPEN",
                    )
                )
                new_glosas_created += 1

            elif (
                unit_tuss_cents > 0
                and paid_cents < agreed_total_cents - tolerance_cents
            ):
                glosa_cents = agreed_total_cents - paid_cents
                guide_has_glosa = True
                tuss_underpayment_count += 1
                total_glosa_cents += glosa_cents

                billed_item_id = billed_item.id if billed_item else None
                existing = _glosa_exists(
                    session,
                    guide_id=guide.id,
                    billed_item_id=billed_item_id,
                    glosa_category="TUSS_UNDERPAYMENT",
                    ans_glosa_code="9902",
                )
                if existing is not None:
                    existing_glosas_skipped += 1
                    continue

                rule, justification = build_justification(
                    ans_glosa_code="9902",
                    numero_guia=guide.provider_guide_number,
                    senha_autorizacao=guide.authorization_password,
                    codigo_tuss=ret_item.tuss_code,
                    data_execucao=guide.execution_date.isoformat(),
                    billed_cents=billed_cents,
                    agreed_cents=agreed_total_cents,
                    paid_cents=paid_cents,
                    glosa_cents=glosa_cents,
                    numero_lote=numero_lote,
                    protocolo_retorno=parsed.return_protocol,
                    data_envio_lote=data_envio_lote,
                )
                session.add(
                    GlosaItem(
                        tenant_id=tenant_id,
                        insurer_id=insurer.id,
                        guide_id=guide.id,
                        billed_item_id=billed_item_id,
                        return_protocol=parsed.return_protocol,
                        statement_date=parsed.statement_date,
                        deadline_date=deadline_date,
                        glosa_category="TUSS_UNDERPAYMENT",
                        ans_glosa_code="9902",
                        ans_glosa_description=rule.description,
                        reversibility_tier=rule.reversibility_tier,
                        billed_cents=agreed_total_cents,
                        paid_cents=paid_cents,
                        glosa_cents=glosa_cents,
                        custom_justification=justification,
                        status="OPEN",
                    )
                )
                new_glosas_created += 1

        if guide_has_glosa:
            guide.reconciliation_status = "PARTIAL_OR_DENIED"
        else:
            guide.reconciliation_status = "PAID_FULL"
            paid_full_count += 1

    if parsed.batch_numbers:
        referenced_batches = session.exec(
            select(BillingBatch).where(
                BillingBatch.insurer_id == insurer.id,
                BillingBatch.batch_number.in_(parsed.batch_numbers),  # type: ignore[attr-defined]
            )
        ).all()
        for b in referenced_batches:
            if b.id is not None:
                matched_batch_ids.add(b.id)
                batch_cache[b.id] = b

    if matched_batch_ids:
        batch_guides = session.exec(
            select(BilledGuide).where(
                BilledGuide.insurer_id == insurer.id,
                BilledGuide.batch_id.in_(list(matched_batch_ids)),  # type: ignore[attr-defined]
            )
        ).all()
        for guide in batch_guides:
            if guide.id is None or guide.provider_guide_number in returned_guide_numbers:
                continue

            guide.reconciliation_status = "OMITTED_IN_RETURN"
            glosa_cents = guide.total_billed_cents
            if glosa_cents <= 0:
                continue

            omitted_guides_count += 1
            total_glosa_cents += glosa_cents

            existing = _glosa_exists(
                session,
                guide_id=guide.id,
                billed_item_id=None,
                glosa_category="OMITTED_GUIDE",
                ans_glosa_code="9901",
            )
            if existing is not None:
                existing_glosas_skipped += 1
                continue

            first_item = session.exec(
                select(BilledItem).where(BilledItem.guide_id == guide.id)
            ).first()
            tuss_summary = first_item.tuss_code if first_item else "GUIA_COMPLETA"
            batch = batch_cache.get(guide.batch_id) or session.get(
                BillingBatch, guide.batch_id
            )
            numero_lote = batch.batch_number if batch else ""
            data_envio_lote = batch.sent_date.isoformat() if batch else ""

            rule, justification = build_justification(
                ans_glosa_code="9901",
                numero_guia=guide.provider_guide_number,
                senha_autorizacao=guide.authorization_password,
                codigo_tuss=tuss_summary,
                data_execucao=guide.execution_date.isoformat(),
                billed_cents=glosa_cents,
                agreed_cents=glosa_cents,
                paid_cents=0,
                glosa_cents=glosa_cents,
                numero_lote=numero_lote,
                protocolo_retorno=parsed.return_protocol,
                data_envio_lote=data_envio_lote,
            )
            session.add(
                GlosaItem(
                    tenant_id=tenant_id,
                    insurer_id=insurer.id,
                    guide_id=guide.id,
                    billed_item_id=None,
                    return_protocol=parsed.return_protocol,
                    statement_date=parsed.statement_date,
                    deadline_date=deadline_date,
                    glosa_category="OMITTED_GUIDE",
                    ans_glosa_code="9901",
                    ans_glosa_description=rule.description,
                    reversibility_tier=rule.reversibility_tier,
                    billed_cents=glosa_cents,
                    paid_cents=0,
                    glosa_cents=glosa_cents,
                    custom_justification=justification,
                    status="OPEN",
                )
            )
            new_glosas_created += 1

    session.commit()
    return ReconciliationSummary(
        insurer_id=insurer.id,
        return_protocol=parsed.return_protocol,
        statement_date=parsed.statement_date,
        deadline_date=deadline_date,
        matched_guides_count=matched_guides_count,
        paid_full_count=paid_full_count,
        explicit_count=explicit_count,
        omitted_guides_count=omitted_guides_count,
        tuss_underpayment_count=tuss_underpayment_count,
        new_glosas_created=new_glosas_created,
        existing_glosas_skipped=existing_glosas_skipped,
        total_glosa_cents=total_glosa_cents,
    )
