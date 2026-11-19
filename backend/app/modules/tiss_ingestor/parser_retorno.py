from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from app.modules.tiss_ingestor.xml_utils import (
    TissParseError,
    child_text,
    compute_sha256_hex,
    decode_and_parse_xml_bytes,
    decimal_to_cents,
    descendant_text,
    detect_tiss_version,
    find_child,
    find_descendant,
    iter_descendants,
    iter_descendants_any,
    local_tag,
    parse_tiss_date,
    parse_tiss_int,
)


@dataclass(frozen=True)
class ParsedGlosaReason:
    code: str
    description: str


@dataclass(frozen=True)
class ParsedReturnItem:
    sequence_number: int
    tuss_code: str
    description: str
    quantity: int
    informed_cents: int
    paid_cents: int
    declared_glosa_cents: int
    reasons: list[ParsedGlosaReason] = field(default_factory=list)


@dataclass(frozen=True)
class ParsedReturnGuide:
    provider_guide_number: str
    insurer_guide_number: str | None
    batch_number: str | None
    items: list[ParsedReturnItem] = field(default_factory=list)


@dataclass(frozen=True)
class ParsedReturnDemonstrativo:
    ans_code: str
    return_protocol: str
    statement_date: dt.date
    batch_numbers: list[str]
    guides: list[ParsedReturnGuide]
    xml_sha256: str
    encoding: str
    tiss_version: str = "4.01.00"


def parse_return_xml(raw_bytes: bytes) -> ParsedReturnDemonstrativo:
    """Parse TISS v3.05.00 and v4.01.00 demonstrativoAnaliseConta XML payload safely."""
    root, encoding = decode_and_parse_xml_bytes(raw_bytes)
    if local_tag(root) != "mensagemTISS":
        raise TissParseError(
            f"Elemento raiz inválido: esperado 'mensagemTISS', encontrado '{local_tag(root)}'."
        )

    tiss_version = detect_tiss_version(root)
    demo = find_descendant(root, "demonstrativoAnaliseConta")
    if demo is None:
        if find_descendant(root, "loteGuias") is not None:
            raise TissParseError(
                "O arquivo enviado é um Lote de Envio (loteGuias), "
                "mas esta etapa espera um Demonstrativo de Análise de Conta (demonstrativoAnaliseConta)."
            )
        raise TissParseError(
            "Bloco <demonstrativoAnaliseConta> não encontrado no XML TISS."
        )

    cabecalho = find_child(root, "cabecalho")
    cab_demo = find_child(demo, "cabecalhoDemonstrativo")
    ident = find_child(cabecalho, "identificacaoTransacao") if cabecalho is not None else None
    origem = find_child(cabecalho, "origem") if cabecalho is not None else None

    ans_code = (
        child_text(cab_demo, "registroANS")
        or child_text(origem, "registroANS")
        or descendant_text(demo, "registroANS")
    )
    if not ans_code:
        raise TissParseError(
            "Registro ANS da operadora não encontrado no demonstrativo TISS."
        )

    return_protocol = (
        child_text(cab_demo, "numeroDemonstrativo")
        or descendant_text(demo, "numeroProtocolo")
        or descendant_text(demo, "numeroDemonstrativo")
    )
    if not return_protocol:
        raise TissParseError("Número do demonstrativo/protocolo ausente no retorno TISS.")

    statement_date = parse_tiss_date(
        child_text(cab_demo, "dataEmissao")
        or child_text(ident, "dataRegistroTransacao")
    )

    batch_numbers: list[str] = []
    guides: list[ParsedReturnGuide] = []

    protocol_nodes = iter_descendants(demo, "dadosProtocolo")
    if not protocol_nodes:
        protocol_nodes = iter_descendants(demo, "dadosConta")
    if not protocol_nodes:
        protocol_nodes = [demo]

    for prot_node in protocol_nodes:
        batch_num = (
            child_text(prot_node, "numeroLotePrestador")
            or child_text(prot_node, "numeroLote")
            or None
        )
        if batch_num and batch_num not in batch_numbers:
            batch_numbers.append(batch_num)

        guia_nodes = iter_descendants_any(prot_node, ("dadosGuia", "guiaAnalisada"))
        for g_node in guia_nodes:
            provider_guide_number = child_text(g_node, "numeroGuiaPrestador")
            if not provider_guide_number:
                continue
            insurer_guide_number = child_text(g_node, "numeroGuiaOperadora") or None

            # Support TISS 4.01 (<detalhesGuia>) and TISS 3.05 (<detalhesConta>)
            det_nodes = iter_descendants_any(g_node, ("detalhesGuia", "detalhesConta"))

            items: list[ParsedReturnItem] = []
            for idx, det in enumerate(det_nodes, start=1):
                seq = parse_tiss_int(child_text(det, "sequencialItem"), default=idx)
                proc_node = find_child(det, "procedimento")
                if proc_node is None:
                    proc_node = det
                tuss_code = (
                    child_text(proc_node, "codigoProcedimento")
                    or descendant_text(det, "codigoProcedimento")
                )
                desc = (
                    child_text(proc_node, "descricaoProcedimento")
                    or descendant_text(det, "descricaoProcedimento")
                    or f"Procedimento TUSS {tuss_code}"
                )
                qty = max(
                    1,
                    parse_tiss_int(
                        child_text(det, "qtdExecutada")
                        or child_text(det, "quantidadeExecutada"),
                        default=1,
                    ),
                )
                informed_cents = decimal_to_cents(child_text(det, "valorInformado"))
                paid_cents = decimal_to_cents(
                    child_text(det, "valorLiberado")
                    or child_text(det, "valorProcessado")
                )
                declared_glosa_cents = decimal_to_cents(
                    child_text(det, "valorGlosa")
                    or child_text(det, "valorGlosaItem")
                )

                reasons: list[ParsedGlosaReason] = []
                # Support both TISS 4.01 (<motivoGlosa>) and TISS 3.05 (<tipoGlosa>)
                for motivo in iter_descendants_any(det, ("motivoGlosa", "tipoGlosa")):
                    code = child_text(motivo, "codigoGlosa")
                    g_desc = child_text(motivo, "descricaoGlosa")
                    if code:
                        reasons.append(ParsedGlosaReason(code=code, description=g_desc))

                if not reasons:
                    direct_code = child_text(det, "codigoGlosa")
                    if direct_code:
                        reasons.append(
                            ParsedGlosaReason(
                                code=direct_code,
                                description=child_text(det, "descricaoGlosa"),
                            )
                        )

                items.append(
                    ParsedReturnItem(
                        sequence_number=seq,
                        tuss_code=tuss_code,
                        description=desc,
                        quantity=qty,
                        informed_cents=informed_cents,
                        paid_cents=paid_cents,
                        declared_glosa_cents=declared_glosa_cents,
                        reasons=reasons,
                    )
                )

            guides.append(
                ParsedReturnGuide(
                    provider_guide_number=provider_guide_number,
                    insurer_guide_number=insurer_guide_number,
                    batch_number=batch_num,
                    items=items,
                )
            )

    return ParsedReturnDemonstrativo(
        ans_code=ans_code,
        return_protocol=return_protocol,
        statement_date=statement_date,
        batch_numbers=batch_numbers,
        guides=guides,
        xml_sha256=compute_sha256_hex(raw_bytes),
        encoding=encoding,
        tiss_version=tiss_version,
    )
