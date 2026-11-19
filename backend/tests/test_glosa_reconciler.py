from __future__ import annotations

import datetime as dt

from sqlmodel import Session, select

from app.config import SAMPLE_TISS_DIR
from app.models.entities import GlosaItem, HealthInsurer
from app.modules.glosa_auditor.reconciler import (
    compute_sla_metrics,
    ingest_billing_batch,
    reconcile_return_demonstrativo,
)
from app.modules.tiss_ingestor.parser_envio import parse_billing_xml
from app.modules.tiss_ingestor.parser_retorno import parse_return_xml
from app.seed import ensure_sample_fixtures_exist, import_tuss_csv_bytes


def test_reconciler_detects_all_leakage_categories_and_is_idempotent(
    db_session: Session,
) -> None:
    ensure_sample_fixtures_exist(SAMPLE_TISS_DIR)
    csv_bytes = (SAMPLE_TISS_DIR / "tabela_tuss_acordada.csv").read_bytes()

    ins_vida = HealthInsurer(
        ans_code="326305",
        name="Operadora Saúde Vida",
        cnpj="22334455000101",
        appeal_deadline_days=30,
    )
    ins_med = HealthInsurer(
        ans_code="359017",
        name="Convênio MedPlus",
        cnpj="33445566000102",
        appeal_deadline_days=45,
    )
    db_session.add(ins_vida)
    db_session.add(ins_med)
    db_session.commit()
    db_session.refresh(ins_vida)
    db_session.refresh(ins_med)
    assert ins_vida.id is not None and ins_med.id is not None

    import_tuss_csv_bytes(db_session, ins_vida.id, csv_bytes)
    import_tuss_csv_bytes(db_session, ins_med.id, csv_bytes)

    oct_envio = parse_billing_xml(
        (SAMPLE_TISS_DIR / "lote_envio_spsadt_outubro.xml").read_bytes()
    )
    oct_retorno = parse_return_xml(
        (SAMPLE_TISS_DIR / "demonstrativo_retorno_outubro.xml").read_bytes()
    )

    ingest_res = ingest_billing_batch(db_session, oct_envio)
    assert not ingest_res.already_imported
    assert ingest_res.guides_imported == 25
    assert ingest_res.total_billed_cents == 1114950

    rec_oct = reconcile_return_demonstrativo(db_session, oct_retorno)
    assert rec_oct.paid_full_count == 13
    assert rec_oct.explicit_count == 6
    assert rec_oct.tuss_underpayment_count == 3
    assert rec_oct.omitted_guides_count == 3
    assert rec_oct.new_glosas_created == 12
    assert rec_oct.total_glosa_cents == 530000

    # November pair
    nov_envio = parse_billing_xml(
        (SAMPLE_TISS_DIR / "lote_envio_consultas_novembro.xml").read_bytes()
    )
    nov_retorno = parse_return_xml(
        (SAMPLE_TISS_DIR / "demonstrativo_retorno_novembro.xml").read_bytes()
    )
    ingest_billing_batch(db_session, nov_envio)
    rec_nov = reconcile_return_demonstrativo(db_session, nov_retorno)
    assert rec_nov.paid_full_count == 6
    assert rec_nov.explicit_count == 3
    assert rec_nov.tuss_underpayment_count == 2
    assert rec_nov.omitted_guides_count == 1
    assert rec_nov.new_glosas_created == 6
    assert rec_nov.total_glosa_cents == 81000

    # Re-ingesting and re-reconciling must be strictly idempotent
    ingest_repeat = ingest_billing_batch(db_session, oct_envio)
    assert ingest_repeat.already_imported is True

    rec_repeat = reconcile_return_demonstrativo(db_session, oct_retorno)
    assert rec_repeat.new_glosas_created == 0
    assert rec_repeat.existing_glosas_skipped == 12

    all_glosas = list(db_session.exec(select(GlosaItem)).all())
    assert len(all_glosas) == 18
    for g in all_glosas:
        assert isinstance(g.billed_cents, int)
        assert isinstance(g.paid_cents, int)
        assert isinstance(g.glosa_cents, int)
        assert g.glosa_cents > 0


def test_sla_metrics_and_priority_score() -> None:
    today = dt.date(2026, 11, 18)
    days_left, expired, score = compute_sla_metrics(
        dt.date(2026, 11, 22), 85000, reference_date=today
    )
    assert days_left == 4
    assert expired is False
    assert score == 85000 // 4

    days_past, expired_past, score_past = compute_sla_metrics(
        dt.date(2026, 11, 17), 85000, reference_date=today
    )
    assert days_past == -1
    assert expired_past is True
    assert score_past == 0
