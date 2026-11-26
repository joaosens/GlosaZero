from __future__ import annotations

import csv
import datetime as dt
import io
import sys
from pathlib import Path

from sqlmodel import Session, select

from app.config import REPO_ROOT, SAMPLE_TISS_DIR
from app.models.entities import GlosaItem, HealthInsurer, TussPriceRule
from app.modules.glosa_auditor.reconciler import (
    ingest_billing_batch,
    reconcile_return_demonstrativo,
)
from app.modules.saas_auth import ensure_default_tenant
from app.modules.tiss_ingestor.parser_envio import parse_billing_xml
from app.modules.tiss_ingestor.parser_retorno import parse_return_xml
from app.modules.tiss_ingestor.xml_utils import decimal_to_cents

REQUIRED_FIXTURE_FILES = (
    "tabela_tuss_acordada.csv",
    "lote_envio_spsadt_outubro.xml",
    "demonstrativo_retorno_outubro.xml",
    "lote_envio_consultas_novembro.xml",
    "demonstrativo_retorno_novembro.xml",
)


def ensure_sample_fixtures_exist(sample_dir: Path = SAMPLE_TISS_DIR) -> None:
    sample_dir.mkdir(parents=True, exist_ok=True)
    missing = any(not (sample_dir / fname).exists() for fname in REQUIRED_FIXTURE_FILES)
    stale = False
    if not missing:
        expected_oct_statement = (dt.date.today() - dt.timedelta(days=26)).isoformat()
        oct_ret_text = (sample_dir / "demonstrativo_retorno_outubro.xml").read_text(
            encoding="iso-8859-1", errors="ignore"
        )
        if expected_oct_statement not in oct_ret_text:
            stale = True

    if missing or stale:
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from scripts.generate_tiss_fixtures import generate_all_fixtures

        generate_all_fixtures(output_dir=sample_dir)


def _refresh_tenant_glosa_dates(session: Session, tenant_id: str) -> None:
    today = dt.date.today()
    oct_stmt = today - dt.timedelta(days=26)
    oct_deadline = oct_stmt + dt.timedelta(days=30)
    nov_stmt = today - dt.timedelta(days=12)
    nov_deadline = nov_stmt + dt.timedelta(days=45)

    glosas = list(
        session.exec(
            select(GlosaItem).where(GlosaItem.tenant_id == tenant_id)
        ).all()
    )
    changed = False
    for g in glosas:
        if g.return_protocol == "PROT-326305-202610":
            if g.statement_date != oct_stmt or g.deadline_date != oct_deadline:
                g.statement_date = oct_stmt
                g.deadline_date = oct_deadline
                session.add(g)
                changed = True
        elif g.return_protocol == "PROT-359017-202611":
            if g.statement_date != nov_stmt or g.deadline_date != nov_deadline:
                g.statement_date = nov_stmt
                g.deadline_date = nov_deadline
                session.add(g)
                changed = True
    if changed:
        session.commit()


def import_tuss_csv_bytes(
    session: Session,
    insurer_id: int,
    raw_bytes: bytes,
    tenant_id: str = "default",
) -> tuple[int, int]:
    """Import TUSS price rules from CSV bytes into an insurer. Returns (imported, updated)."""
    text: str | None = None
    for enc in ("utf-8-sig", "utf-8", "iso-8859-1"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("Não foi possível decodificar o arquivo CSV TUSS.")

    sample_line = text.splitlines()[0] if text.splitlines() else ""
    delimiter = ";" if sample_line.count(";") > sample_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)

    imported = 0
    updated = 0
    for row in reader:
        normalized = {
            (k or "").strip().lower(): (v or "").strip() for k, v in row.items()
        }
        tuss_code = (
            normalized.get("tuss_code")
            or normalized.get("codigo_tuss")
            or normalized.get("codigo")
            or ""
        )
        description = (
            normalized.get("description")
            or normalized.get("descricao")
            or normalized.get("procedimento")
            or f"Procedimento TUSS {tuss_code}"
        )
        raw_cents = normalized.get("agreed_unit_cents")
        raw_brl = (
            normalized.get("agreed_price_brl")
            or normalized.get("valor_acordado")
            or normalized.get("valor")
        )
        if not tuss_code:
            continue

        if raw_cents is not None and raw_cents != "":
            cents = int(raw_cents)
        elif raw_brl is not None and raw_brl != "":
            cents = decimal_to_cents(raw_brl)
        else:
            continue

        existing = session.exec(
            select(TussPriceRule).where(
                TussPriceRule.insurer_id == insurer_id,
                TussPriceRule.tuss_code == tuss_code,
            )
        ).first()
        if existing is not None:
            existing.description = description
            existing.agreed_unit_cents = cents
            updated += 1
        else:
            session.add(
                TussPriceRule(
                    tenant_id=tenant_id,
                    insurer_id=insurer_id,
                    tuss_code=tuss_code,
                    description=description,
                    agreed_unit_cents=cents,
                )
            )
            imported += 1

    session.commit()
    return imported, updated


def seed_demo_data(
    session: Session,
    force: bool = False,
    tenant_id: str = "default",
) -> dict[str, int | bool]:
    ensure_sample_fixtures_exist(SAMPLE_TISS_DIR)
    if tenant_id == "default":
        ensure_default_tenant(session)

    existing_insurer = session.exec(
        select(HealthInsurer).where(HealthInsurer.tenant_id == tenant_id)
    ).first()
    if existing_insurer is not None and not force:
        _refresh_tenant_glosa_dates(session, tenant_id)
        insurers = list(
            session.exec(
                select(HealthInsurer).where(HealthInsurer.tenant_id == tenant_id)
            ).all()
        )
        tuss_rules = list(
            session.exec(
                select(TussPriceRule).where(TussPriceRule.tenant_id == tenant_id)
            ).all()
        )
        open_glosas = list(
            session.exec(
                select(GlosaItem).where(
                    GlosaItem.tenant_id == tenant_id,
                    GlosaItem.status == "OPEN",
                )
            ).all()
        )
        return {
            "seeded": False,
            "insurers_count": len(insurers),
            "tuss_rules_count": len(tuss_rules),
            "glosas_open_count": len(open_glosas),
            "total_open_glosa_cents": sum(g.glosa_cents for g in open_glosas),
        }

    ensure_sample_fixtures_exist(SAMPLE_TISS_DIR)

    demo_insurers = [
        {
            "ans_code": "326305",
            "name": "Operadora Saúde Vida",
            "cnpj": "22334455000101",
            "appeal_deadline_days": 30,
        },
        {
            "ans_code": "359017",
            "name": "Convênio MedPlus",
            "cnpj": "33445566000102",
            "appeal_deadline_days": 45,
        },
    ]

    insurer_records: list[HealthInsurer] = []
    for spec in demo_insurers:
        ins = session.exec(
            select(HealthInsurer).where(
                HealthInsurer.tenant_id == tenant_id,
                HealthInsurer.ans_code == spec["ans_code"],
            )
        ).first()
        if ins is None:
            ins = HealthInsurer(
                tenant_id=tenant_id,
                ans_code=str(spec["ans_code"]),
                name=str(spec["name"]),
                cnpj=str(spec["cnpj"]),
                appeal_deadline_days=int(spec["appeal_deadline_days"]),
            )
            session.add(ins)
            session.commit()
            session.refresh(ins)
        insurer_records.append(ins)

    csv_bytes = (SAMPLE_TISS_DIR / "tabela_tuss_acordada.csv").read_bytes()
    for ins in insurer_records:
        assert ins.id is not None
        import_tuss_csv_bytes(session, ins.id, csv_bytes, tenant_id=tenant_id)

    pairs = [
        ("lote_envio_spsadt_outubro.xml", "demonstrativo_retorno_outubro.xml"),
        ("lote_envio_consultas_novembro.xml", "demonstrativo_retorno_novembro.xml"),
    ]
    for envio_name, retorno_name in pairs:
        envio_bytes = (SAMPLE_TISS_DIR / envio_name).read_bytes()
        retorno_bytes = (SAMPLE_TISS_DIR / retorno_name).read_bytes()
        ingest_billing_batch(session, parse_billing_xml(envio_bytes), tenant_id=tenant_id)
        reconcile_return_demonstrativo(
            session, parse_return_xml(retorno_bytes), tenant_id=tenant_id
        )

    _refresh_tenant_glosa_dates(session, tenant_id)

    insurers = list(
        session.exec(
            select(HealthInsurer).where(HealthInsurer.tenant_id == tenant_id)
        ).all()
    )
    tuss_rules = list(
        session.exec(
            select(TussPriceRule).where(TussPriceRule.tenant_id == tenant_id)
        ).all()
    )
    open_glosas = list(
        session.exec(
            select(GlosaItem).where(
                GlosaItem.tenant_id == tenant_id,
                GlosaItem.status == "OPEN",
            )
        ).all()
    )
    return {
        "seeded": True,
        "insurers_count": len(insurers),
        "tuss_rules_count": len(tuss_rules),
        "glosas_open_count": len(open_glosas),
        "total_open_glosa_cents": sum(g.glosa_cents for g in open_glosas),
    }
