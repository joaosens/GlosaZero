from __future__ import annotations

import pytest

from app.config import SAMPLE_TISS_DIR
from app.modules.tiss_appeal_builder.epilogo_hash import compute_tiss_epilogo_hash
from app.modules.tiss_ingestor.parser_envio import parse_billing_xml
from app.modules.tiss_ingestor.parser_retorno import parse_return_xml
from app.modules.tiss_ingestor.xml_utils import (
    TissParseError,
    decode_and_parse_xml_bytes,
    descendant_text,
)
from app.seed import ensure_sample_fixtures_exist


def test_parse_iso8859_1_prefixed_october_fixtures() -> None:
    ensure_sample_fixtures_exist(SAMPLE_TISS_DIR)
    envio_bytes = (SAMPLE_TISS_DIR / "lote_envio_spsadt_outubro.xml").read_bytes()
    retorno_bytes = (SAMPLE_TISS_DIR / "demonstrativo_retorno_outubro.xml").read_bytes()

    envio = parse_billing_xml(envio_bytes)
    assert envio.encoding == "ISO-8859-1"
    assert envio.ans_code == "326305"
    assert envio.batch_number == "LOTE-202610-01"
    assert envio.guide_type == "SP_SADT"
    assert len(envio.guides) == 25
    assert envio.total_billed_cents == 1114950
    assert isinstance(envio.total_billed_cents, int)
    assert any("José" in g.beneficiary_name for g in envio.guides)

    retorno = parse_return_xml(retorno_bytes)
    assert retorno.encoding == "ISO-8859-1"
    assert retorno.ans_code == "326305"
    assert retorno.return_protocol == "PROT-326305-202610"
    assert len(retorno.guides) == 22

    for raw in (envio_bytes, retorno_bytes):
        root, _ = decode_and_parse_xml_bytes(raw)
        declared_hash = descendant_text(root, "hash")
        assert declared_hash == compute_tiss_epilogo_hash(root)


def test_parse_utf8_default_namespace_november_fixtures() -> None:
    ensure_sample_fixtures_exist(SAMPLE_TISS_DIR)
    envio_bytes = (SAMPLE_TISS_DIR / "lote_envio_consultas_novembro.xml").read_bytes()
    retorno_bytes = (SAMPLE_TISS_DIR / "demonstrativo_retorno_novembro.xml").read_bytes()

    envio = parse_billing_xml(envio_bytes)
    assert envio.encoding == "UTF-8"
    assert envio.ans_code == "359017"
    assert envio.batch_number == "LOTE-202611-02"
    assert envio.guide_type == "CONSULTA"
    assert len(envio.guides) == 12
    assert envio.total_billed_cents == 216000

    retorno = parse_return_xml(retorno_bytes)
    assert retorno.encoding == "UTF-8"
    assert retorno.ans_code == "359017"
    assert retorno.return_protocol == "PROT-359017-202611"
    assert len(retorno.guides) == 11

    for raw in (envio_bytes, retorno_bytes):
        root, _ = decode_and_parse_xml_bytes(raw)
        declared_hash = descendant_text(root, "hash")
        assert declared_hash == compute_tiss_epilogo_hash(root)


def test_rejects_swapped_billing_and_return_files() -> None:
    ensure_sample_fixtures_exist(SAMPLE_TISS_DIR)
    envio_bytes = (SAMPLE_TISS_DIR / "lote_envio_spsadt_outubro.xml").read_bytes()
    retorno_bytes = (SAMPLE_TISS_DIR / "demonstrativo_retorno_outubro.xml").read_bytes()

    with pytest.raises(TissParseError):
        parse_billing_xml(retorno_bytes)
    with pytest.raises(TissParseError):
        parse_return_xml(envio_bytes)
