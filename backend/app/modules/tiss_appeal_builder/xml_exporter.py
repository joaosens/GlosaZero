from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from xml.etree import ElementTree as ET

from app.config import Settings
from app.models.entities import AppealBatch, BilledGuide, BilledItem, GlosaItem, HealthInsurer
from app.modules.tiss_appeal_builder.epilogo_hash import (
    compute_tiss_epilogo_hash,
    sanitize_latin1,
)

TISS_NS = "http://www.ans.gov.br/padroes/tiss/schemas"


def cents_to_decimal_str(cents: int) -> str:
    value = (Decimal(cents) / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return f"{value:.2f}"


def _sub(parent: ET.Element, tag: str, text: str | None = None) -> ET.Element:
    elem = ET.SubElement(parent, f"{{{TISS_NS}}}{tag}")
    if text is not None:
        elem.text = sanitize_latin1(text)
    return elem


def build_appeal_xml_bytes(
    *,
    appeal_batch: AppealBatch,
    insurer: HealthInsurer,
    items: list[tuple[GlosaItem, BilledGuide, BilledItem | None]],
    settings: Settings,
    tiss_version: Literal["3.05.00", "4.01.00"] = "4.01.00",
) -> tuple[bytes, str]:
    """Build official TISS v3.05.00 or v4.01.00 loteRecursoGlosa XML encoded in ISO-8859-1."""
    ET.register_namespace("ans", TISS_NS)

    created_dt = appeal_batch.created_at
    created_date = created_dt.date().isoformat()
    created_time = created_dt.strftime("%H:%M:%S")

    root = ET.Element(f"{{{TISS_NS}}}mensagemTISS")

    cabecalho = _sub(root, "cabecalho")
    ident = _sub(cabecalho, "identificacaoTransacao")
    _sub(ident, "tipoTransacao", "RECURSO_GLOSA")
    _sub(ident, "sequencialTransacao", str(appeal_batch.appeal_lot_number))
    _sub(ident, "dataRegistroTransacao", created_date)
    _sub(ident, "horaRegistroTransacao", created_time)

    origem = _sub(cabecalho, "origem")
    id_prest = _sub(origem, "identificacaoPrestador")
    _sub(id_prest, "CNPJ", settings.CLINIC_CNPJ)

    destino = _sub(cabecalho, "destino")
    _sub(destino, "registroANS", insurer.ans_code)

    if tiss_version == "3.05.00":
        _sub(cabecalho, "versaoPadrao", "3.05.00")
    else:
        _sub(cabecalho, "Padrao", "4.01.00")

    ppo = _sub(root, "prestadorParaOperadora")
    recurso_glosa = _sub(ppo, "recursoGlosa")
    guia_rec = _sub(recurso_glosa, "guiaRecursoGlosa")

    _sub(guia_rec, "registroANS", insurer.ans_code)
    _sub(guia_rec, "numeroGuiaRecGlosaPrestador", str(appeal_batch.appeal_lot_number))
    _sub(guia_rec, "nomeOperadora", insurer.name)
    _sub(guia_rec, "objetoRecurso", "1")
    _sub(guia_rec, "numeroGuiaPrestador", str(appeal_batch.appeal_lot_number))

    dados_contratado = _sub(guia_rec, "dadosContratado")
    _sub(dados_contratado, "codigoPrestadorNaOperadora", settings.CLINIC_CNES)
    _sub(dados_contratado, "nomeContratado", settings.CLINIC_NAME)

    _sub(guia_rec, "numeroLote", str(appeal_batch.appeal_lot_number))
    _sub(guia_rec, "numeroProtocolo", appeal_batch.origin_protocol_number)

    opcao_recurso = _sub(guia_rec, "opcaoRecurso")

    grouped: dict[str, list[tuple[GlosaItem, BilledGuide, BilledItem | None]]] = (
        defaultdict(list)
    )
    for row in items:
        grouped[row[1].provider_guide_number].append(row)

    for guide_number, guide_rows in grouped.items():
        first_guide = guide_rows[0][1]
        recurso_guia = _sub(opcao_recurso, "recursoGuia")
        _sub(recurso_guia, "numeroGuiaOrigem", guide_number)
        if first_guide.insurer_guide_number:
            _sub(recurso_guia, "numeroGuiaOperadora", first_guide.insurer_guide_number)
        if first_guide.authorization_password:
            _sub(recurso_guia, "senha", first_guide.authorization_password)

        for glosa_item, guide, billed_item in guide_rows:
            itens_guia = _sub(recurso_guia, "itensGuia")
            _sub(itens_guia, "dataInicio", guide.execution_date.isoformat())
            proc = _sub(itens_guia, "procedimento")
            tuss_code = billed_item.tuss_code if billed_item else "00000000"
            proc_desc = (
                billed_item.procedure_description
                if billed_item
                else "Guia completa omitida no demonstrativo"
            )
            _sub(proc, "codigoTabela", "22")
            _sub(proc, "codigoProcedimento", tuss_code)
            _sub(proc, "descricaoProcedimento", proc_desc)
            _sub(itens_guia, "codGlosaItem", glosa_item.ans_glosa_code)
            _sub(
                itens_guia,
                "valorRecursado",
                cents_to_decimal_str(glosa_item.glosa_cents),
            )
            _sub(itens_guia, "justificativaItem", glosa_item.custom_justification)

    _sub(
        guia_rec,
        "valorTotalRecursado",
        cents_to_decimal_str(appeal_batch.total_appealed_cents),
    )
    _sub(guia_rec, "dataRecurso", created_date)

    tiss_hash = compute_tiss_epilogo_hash(root)
    epilogo = _sub(root, "epilogo")
    _sub(epilogo, "hash", tiss_hash)

    ET.indent(root, space="  ")
    xml_body = sanitize_latin1(ET.tostring(root, encoding="unicode"))
    xml_bytes = (
        '<?xml version="1.0" encoding="ISO-8859-1"?>\n' + xml_body + "\n"
    ).encode("iso-8859-1")
    return xml_bytes, tiss_hash
