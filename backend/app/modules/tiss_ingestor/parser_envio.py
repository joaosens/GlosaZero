from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from xml.etree.ElementTree import Element

from app.modules.tiss_ingestor.xml_utils import (
    TissParseError,
    apply_reduction_factor_cents,
    child_text,
    compute_sha256_hex,
    decode_and_parse_xml_bytes,
    decimal_to_cents,
    descendant_text,
    detect_tiss_version,
    find_child,
    find_children,
    find_descendant,
    iter_descendants,
    iter_descendants_any,
    local_tag,
    parse_tiss_date,
    parse_tiss_int,
)


@dataclass(frozen=True)
class ParsedBilledItem:
    sequence_number: int
    tuss_code: str
    procedure_description: str
    quantity: int
    unit_billed_cents: int
    total_billed_cents: int


@dataclass(frozen=True)
class ParsedBilledGuide:
    provider_guide_number: str
    insurer_guide_number: str | None
    authorization_password: str | None
    beneficiary_card: str
    beneficiary_name: str
    execution_date: dt.date
    total_billed_cents: int
    items: list[ParsedBilledItem] = field(default_factory=list)


@dataclass(frozen=True)
class ParsedBillingBatch:
    ans_code: str
    batch_number: str
    protocol_number: str | None
    guide_type: str  # "SP_SADT" | "CONSULTA"
    sent_date: dt.date
    total_billed_cents: int
    guides: list[ParsedBilledGuide]
    xml_sha256: str
    encoding: str
    tiss_version: str = "4.01.00"


def _parse_spsadt_guide(guia: Element, sent_date: dt.date) -> ParsedBilledGuide:
    cab_guia = find_child(guia, "cabecalhoGuia")
    provider_guide_number = (
        child_text(cab_guia, "numeroGuiaPrestador")
        or descendant_text(guia, "numeroGuiaPrestador")
    )
    if not provider_guide_number:
        raise TissParseError("Guia SP/SADT sem numeroGuiaPrestador.")

    dados_auth = find_child(guia, "dadosAutorizacao")
    insurer_guide_number = (
        child_text(dados_auth, "numeroGuiaOperadora")
        or descendant_text(guia, "numeroGuiaOperadora")
        or None
    )
    authorization_password = (
        child_text(dados_auth, "senha")
        or descendant_text(guia, "senha")
        or None
    )

    dados_ben = find_child(guia, "dadosBeneficiario")
    beneficiary_card = (
        child_text(dados_ben, "numeroCarteira")
        or descendant_text(guia, "numeroCarteira")
        or "00000000000000"
    )
    beneficiary_name = (
        child_text(dados_ben, "nomeBeneficiario")
        or descendant_text(guia, "nomeBeneficiario")
        or "Beneficiário não informado"
    )

    dados_atend = find_child(guia, "dadosAtendimento")
    raw_exec_date = (
        child_text(dados_atend, "dataAtendimento")
        or descendant_text(guia, "dataExecucao")
        or descendant_text(guia, "dataAtendimento")
    )
    execution_date = parse_tiss_date(raw_exec_date, fallback=sent_date)

    items: list[ParsedBilledItem] = []
    # Support both TISS 4.01.00 (<procedimentoExecutado>) and TISS 3.05.00 (<procedimentoRealizado>)
    proc_execs = iter_descendants_any(guia, ("procedimentoExecutado", "procedimentoRealizado"))
    for idx, proc_exec in enumerate(proc_execs, start=1):
        seq = parse_tiss_int(child_text(proc_exec, "sequencialItem"), default=idx)
        proc_node = find_child(proc_exec, "procedimento")
        if proc_node is None:
            proc_node = proc_exec
        tuss_code = (
            child_text(proc_node, "codigoProcedimento")
            or descendant_text(proc_exec, "codigoProcedimento")
        )
        if not tuss_code:
            continue
        desc = (
            child_text(proc_node, "descricaoProcedimento")
            or descendant_text(proc_exec, "descricaoProcedimento")
            or f"Procedimento TUSS {tuss_code}"
        )
        qty = max(
            1,
            parse_tiss_int(
                child_text(proc_exec, "quantidadeExecutada")
                or child_text(proc_exec, "qtdExecutada"),
                default=1,
            ),
        )
        raw_unit = (
            child_text(proc_exec, "valorUnitario")
            or child_text(proc_exec, "valorProcedimento")
        )
        raw_total = child_text(proc_exec, "valorTotal")
        raw_factor = child_text(proc_exec, "reducaoAcrescimo")

        if raw_unit and raw_total:
            unit_cents = decimal_to_cents(raw_unit)
            total_cents = decimal_to_cents(raw_total)
        elif raw_unit:
            unit_cents = decimal_to_cents(raw_unit)
            total_cents = apply_reduction_factor_cents(unit_cents * qty, raw_factor)
        elif raw_total:
            total_cents = decimal_to_cents(raw_total)
            unit_cents = total_cents // qty
        else:
            unit_cents = 0
            total_cents = 0

        items.append(
            ParsedBilledItem(
                sequence_number=seq,
                tuss_code=tuss_code,
                procedure_description=desc,
                quantity=qty,
                unit_billed_cents=unit_cents,
                total_billed_cents=total_cents,
            )
        )

    if items:
        guide_total_cents = sum(item.total_billed_cents for item in items)
    else:
        guide_total_cents = decimal_to_cents(descendant_text(guia, "valorTotalGeral"))

    return ParsedBilledGuide(
        provider_guide_number=provider_guide_number,
        insurer_guide_number=insurer_guide_number,
        authorization_password=authorization_password,
        beneficiary_card=beneficiary_card,
        beneficiary_name=beneficiary_name,
        execution_date=execution_date,
        total_billed_cents=guide_total_cents,
        items=items,
    )


def _parse_consulta_guide(guia: Element, sent_date: dt.date) -> ParsedBilledGuide:
    cab_consulta = find_child(guia, "cabecalhoConsulta")
    if cab_consulta is None:
        cab_consulta = find_child(guia, "cabecalhoGuia")
    provider_guide_number = (
        child_text(cab_consulta, "numeroGuiaPrestador")
        or descendant_text(guia, "numeroGuiaPrestador")
    )
    if not provider_guide_number:
        raise TissParseError("Guia Consulta sem numeroGuiaPrestador.")

    insurer_guide_number = descendant_text(guia, "numeroGuiaOperadora") or None
    authorization_password = descendant_text(guia, "senha") or None

    dados_ben = find_child(guia, "dadosBeneficiario")
    beneficiary_card = (
        child_text(dados_ben, "numeroCarteira")
        or descendant_text(guia, "numeroCarteira")
        or "00000000000000"
    )
    beneficiary_name = (
        child_text(dados_ben, "nomeBeneficiario")
        or descendant_text(guia, "nomeBeneficiario")
        or "Beneficiário não informado"
    )

    dados_atend = find_child(guia, "dadosAtendimento")
    execution_date = parse_tiss_date(
        child_text(dados_atend, "dataAtendimento")
        or descendant_text(guia, "dataAtendimento")
        or descendant_text(guia, "dataExecucao"),
        fallback=sent_date,
    )

    items: list[ParsedBilledItem] = []
    proc_execs = iter_descendants_any(guia, ("procedimentoExecutado", "procedimentoRealizado"))
    if proc_execs:
        for idx, proc_exec in enumerate(proc_execs, start=1):
            proc_node = find_child(proc_exec, "procedimento")
            if proc_node is None:
                proc_node = proc_exec
            tuss_code = child_text(proc_node, "codigoProcedimento")
            if not tuss_code:
                continue
            desc = (
                child_text(proc_node, "descricaoProcedimento")
                or f"Consulta TUSS {tuss_code}"
            )
            qty = max(
                1,
                parse_tiss_int(
                    child_text(proc_exec, "quantidadeExecutada")
                    or child_text(proc_exec, "qtdExecutada"),
                    default=1,
                ),
            )
            unit_cents = decimal_to_cents(
                child_text(proc_exec, "valorUnitario")
                or child_text(proc_exec, "valorProcedimento")
                or child_text(proc_exec, "valorTotal")
            )
            total_cents = decimal_to_cents(child_text(proc_exec, "valorTotal")) or (
                unit_cents * qty
            )
            items.append(
                ParsedBilledItem(
                    sequence_number=parse_tiss_int(
                        child_text(proc_exec, "sequencialItem"), default=idx
                    ),
                    tuss_code=tuss_code,
                    procedure_description=desc,
                    quantity=qty,
                    unit_billed_cents=unit_cents,
                    total_billed_cents=total_cents,
                )
            )
    else:
        proc_node = (
            find_child(dados_atend, "procedimento")
            if dados_atend is not None
            else find_descendant(guia, "procedimento")
        )
        if proc_node is not None:
            tuss_code = child_text(proc_node, "codigoProcedimento")
            desc = (
                child_text(proc_node, "descricaoProcedimento")
                or "Consulta em consultório"
            )
            raw_val = (
                child_text(proc_node, "valorProcedimento")
                or child_text(proc_node, "valorTotal")
                or child_text(proc_node, "valorUnitario")
            )
            val_cents = decimal_to_cents(raw_val)
            if tuss_code:
                items.append(
                    ParsedBilledItem(
                        sequence_number=1,
                        tuss_code=tuss_code,
                        procedure_description=desc,
                        quantity=1,
                        unit_billed_cents=val_cents,
                        total_billed_cents=val_cents,
                    )
                )

    guide_total_cents = sum(item.total_billed_cents for item in items)
    return ParsedBilledGuide(
        provider_guide_number=provider_guide_number,
        insurer_guide_number=insurer_guide_number,
        authorization_password=authorization_password,
        beneficiary_card=beneficiary_card,
        beneficiary_name=beneficiary_name,
        execution_date=execution_date,
        total_billed_cents=guide_total_cents,
        items=items,
    )


def parse_billing_xml(raw_bytes: bytes) -> ParsedBillingBatch:
    """Parse TISS v3.05.00 and v4.01.00 loteGuias XML payload (SP/SADT or Consulta) safely."""
    root, encoding = decode_and_parse_xml_bytes(raw_bytes)
    if local_tag(root) != "mensagemTISS":
        raise TissParseError(
            f"Elemento raiz inválido: esperado 'mensagemTISS', encontrado '{local_tag(root)}'."
        )

    tiss_version = detect_tiss_version(root)
    lote_guias = find_descendant(root, "loteGuias")
    if lote_guias is None:
        if find_descendant(root, "demonstrativoAnaliseConta") is not None:
            raise TissParseError(
                "O arquivo enviado é um Demonstrativo de Retorno (demonstrativoAnaliseConta), "
                "mas esta etapa espera um Lote de Envio (loteGuias)."
            )
        raise TissParseError("Bloco <loteGuias> não encontrado no XML TISS.")

    cabecalho = find_child(root, "cabecalho")
    ident = find_child(cabecalho, "identificacaoTransacao") if cabecalho is not None else None
    destino = find_child(cabecalho, "destino") if cabecalho is not None else None

    sent_date = parse_tiss_date(child_text(ident, "dataRegistroTransacao"))
    ans_code = (
        child_text(destino, "registroANS")
        or descendant_text(lote_guias, "registroANS")
    )
    if not ans_code:
        raise TissParseError("Registro ANS da operadora não encontrado no cabeçalho TISS.")

    batch_number = child_text(lote_guias, "numeroLote")
    if not batch_number:
        raise TissParseError("Tag <numeroLote> obrigatória ausente em <loteGuias>.")

    protocol_number = child_text(lote_guias, "numeroProtocolo") or None

    guias_container = find_child(lote_guias, "guiasTISS")
    if guias_container is None:
        guias_container = lote_guias
    spsadt_nodes = find_children(guias_container, "guiaSP-SADT")
    if not spsadt_nodes:
        spsadt_nodes = iter_descendants(guias_container, "guiaSP-SADT")

    consulta_nodes = find_children(guias_container, "guiaConsulta")
    if not consulta_nodes:
        consulta_nodes = iter_descendants(guias_container, "guiaConsulta")

    guides: list[ParsedBilledGuide] = []
    if spsadt_nodes:
        guide_type = "SP_SADT"
        for node in spsadt_nodes:
            guides.append(_parse_spsadt_guide(node, sent_date))
    elif consulta_nodes:
        guide_type = "CONSULTA"
        for node in consulta_nodes:
            guides.append(_parse_consulta_guide(node, sent_date))
    else:
        raise TissParseError(
            "Nenhuma guia suportada (<guiaSP-SADT> ou <guiaConsulta>) encontrada em <loteGuias>."
        )

    total_billed_cents = sum(g.total_billed_cents for g in guides)
    return ParsedBillingBatch(
        ans_code=ans_code,
        batch_number=batch_number,
        protocol_number=protocol_number,
        guide_type=guide_type,
        sent_date=sent_date,
        total_billed_cents=total_billed_cents,
        guides=guides,
        xml_sha256=compute_sha256_hex(raw_bytes),
        encoding=encoding,
        tiss_version=tiss_version,
    )
