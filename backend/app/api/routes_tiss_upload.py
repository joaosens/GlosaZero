from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlmodel import Session

from app.config import SAMPLE_TISS_DIR, get_settings
from app.db import get_session
from app.models.entities import HealthInsurer
from app.modules.glosa_auditor.reconciler import (
    ingest_billing_batch,
    reconcile_return_demonstrativo,
)
from app.modules.saas_auth import TenantContext, get_tenant_context
from app.modules.tiss_ingestor.parser_envio import parse_billing_xml
from app.modules.tiss_ingestor.parser_retorno import parse_return_xml
from app.modules.tiss_ingestor.xml_utils import TissParseError, XmlSecurityError
from app.schemas.api import (
    BillingUploadResponse,
    ReturnUploadResponse,
    SampleFileInfo,
)
from app.seed import ensure_sample_fixtures_exist

router = APIRouter(prefix="/api/tiss", tags=["TISS XML Ingestion"])

_SAMPLE_CATALOG: list[tuple[str, str, str, str]] = [
    (
        "lote_envio_spsadt_outubro.xml",
        "BILLING_XML",
        "ISO-8859-1",
        "Lote Envio SP/SADT Outubro (25 guias, prefixo ans:, Operadora Saúde Vida 326305)",
    ),
    (
        "demonstrativo_retorno_outubro.xml",
        "RETURN_XML",
        "ISO-8859-1",
        "Demonstrativo Retorno Outubro (6 glosas ANS, 3 subpagamentos TUSS, 3 guias omissas)",
    ),
    (
        "lote_envio_consultas_novembro.xml",
        "BILLING_XML",
        "UTF-8",
        "Lote Envio Consultas Novembro (12 guias, default namespace, Convênio MedPlus 359017)",
    ),
    (
        "demonstrativo_retorno_novembro.xml",
        "RETURN_XML",
        "UTF-8",
        "Demonstrativo Retorno Novembro (3 glosas ANS, 2 subpagamentos TUSS, 1 guia omissa)",
    ),
    (
        "tabela_tuss_acordada.csv",
        "TUSS_CSV",
        "UTF-8",
        "Tabela TUSS contratada de referência (15 procedimentos médicos/exames)",
    ),
]


def _validate_upload_size(raw_bytes: bytes) -> None:
    max_mb = get_settings().MAX_UPLOAD_MB
    if len(raw_bytes) > max_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"Arquivo excede o limite máximo permitido de {max_mb} MB.",
        )


@router.post("/upload-billing", response_model=BillingUploadResponse)
async def upload_billing_xml(
    file: UploadFile = File(...),
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> BillingUploadResponse:
    raw_bytes = await file.read()
    _validate_upload_size(raw_bytes)
    try:
        parsed = parse_billing_xml(raw_bytes)
        result = ingest_billing_batch(session, parsed, tenant_id=ctx.tenant_id)
    except (XmlSecurityError, TissParseError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    insurer = session.get(HealthInsurer, result.insurer_id)
    assert insurer is not None
    return BillingUploadResponse(
        batch_id=result.batch_id,
        insurer_id=result.insurer_id,
        insurer_name=insurer.name,
        ans_code=insurer.ans_code,
        batch_number=result.batch_number,
        guide_type=result.guide_type,
        tiss_version=parsed.tiss_version,
        guides_imported=result.guides_imported,
        total_billed_cents=result.total_billed_cents,
        encoding=parsed.encoding,
        already_imported=result.already_imported,
    )


@router.post("/upload-return", response_model=ReturnUploadResponse)
async def upload_return_xml(
    file: UploadFile = File(...),
    ctx: TenantContext = Depends(get_tenant_context),
    session: Session = Depends(get_session),
) -> ReturnUploadResponse:
    raw_bytes = await file.read()
    _validate_upload_size(raw_bytes)
    try:
        parsed = parse_return_xml(raw_bytes)
        summary = reconcile_return_demonstrativo(
            session, parsed, tenant_id=ctx.tenant_id
        )
    except (XmlSecurityError, TissParseError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    insurer = session.get(HealthInsurer, summary.insurer_id)
    assert insurer is not None
    return ReturnUploadResponse(
        insurer_id=summary.insurer_id,
        insurer_name=insurer.name,
        ans_code=insurer.ans_code,
        return_protocol=summary.return_protocol,
        statement_date=summary.statement_date,
        deadline_date=summary.deadline_date,
        tiss_version=parsed.tiss_version,
        matched_guides_count=summary.matched_guides_count,
        paid_full_count=summary.paid_full_count,
        explicit_count=summary.explicit_count,
        omitted_guides_count=summary.omitted_guides_count,
        tuss_underpayment_count=summary.tuss_underpayment_count,
        new_glosas_created=summary.new_glosas_created,
        existing_glosas_skipped=summary.existing_glosas_skipped,
        total_glosa_cents=summary.total_glosa_cents,
        encoding=parsed.encoding,
    )


@router.get("/samples", response_model=list[SampleFileInfo])
def list_sample_files() -> list[SampleFileInfo]:
    ensure_sample_fixtures_exist(SAMPLE_TISS_DIR)
    items: list[SampleFileInfo] = []
    for filename, kind, encoding, description in _SAMPLE_CATALOG:
        path = SAMPLE_TISS_DIR / filename
        if path.exists():
            items.append(
                SampleFileInfo(
                    filename=filename,
                    kind=kind,  # type: ignore[arg-type]
                    encoding=encoding,
                    size_bytes=path.stat().st_size,
                    description=description,
                )
            )
    return items


@router.get("/samples/{filename}")
def download_sample_file(filename: str) -> FileResponse:
    ensure_sample_fixtures_exist(SAMPLE_TISS_DIR)
    allowed_names = {entry[0] for entry in _SAMPLE_CATALOG}
    if filename not in allowed_names:
        raise HTTPException(status_code=404, detail="Arquivo de exemplo não encontrado.")
    path = (SAMPLE_TISS_DIR / filename).resolve()
    if not path.exists() or path.parent != SAMPLE_TISS_DIR.resolve():
        raise HTTPException(status_code=404, detail="Arquivo de exemplo não encontrado.")
    media_type = "text/csv" if filename.endswith(".csv") else "application/xml"
    return FileResponse(path=path, media_type=media_type, filename=filename)
