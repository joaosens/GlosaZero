from __future__ import annotations

import csv
import datetime as dt
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from xml.etree import ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.modules.tiss_appeal_builder.epilogo_hash import (  # noqa: E402
    compute_tiss_epilogo_hash,
    sanitize_latin1,
)

TISS_NS = "http://www.ans.gov.br/padroes/tiss/schemas"
CLINIC_CNPJ = "12345678000195"
CLINIC_CNES = "2078451"

TUSS_CATALOG: list[tuple[str, str, int]] = [
    ("10101012", "Consulta em consultório (no horário normal ou preestabelecido)", 18000),
    ("41101014", "Ressonância magnética de crânio", 85000),
    ("40901106", "Ecocardiograma transtorácico", 38000),
    ("50000470", "Sessão de psicoterapia / terapia ABA", 22000),
    ("40304361", "Hemograma completo", 2800),
    ("40301630", "Creatinina", 1850),
    ("40302040", "Glicose", 1600),
    ("40805018", "Radiografia de tórax PA e perfil", 9500),
    ("40901122", "Eco Doppler colorido de carótidas e vertebrais", 42000),
    ("41001010", "Tomografia computadorizada de crânio", 54000),
    ("40201082", "Endoscopia digestiva alta", 49000),
    ("40201120", "Colonoscopia", 72000),
    ("40101010", "Eletrocardiograma (ECG) convencional", 6500),
    ("20104090", "Infiltração articular ou de bainha tendinosa", 31000),
    ("30101239", "Biópsia de pele e partes moles", 27500),
]

TUSS_BY_CODE = {code: (desc, cents) for code, desc, cents in TUSS_CATALOG}

BENEFICIARIES = [
    "José Carlos de Almeida",
    "Márcia Regina da Silva",
    "Cláudia Ferreira Santos",
    "João Pedro Oliveira",
    "Luís Henrique Costa",
    "Sônia Maria Pereira",
    "André Luiz Rodrigues",
    "Patrícia Gomes Souza",
    "Antônio Marcos Lima",
    "Flávia Cristina Martins",
    "Beatriz Nogueira Rocha",
    "Eduardo Vasconcelos Pinto",
    "Camila Ribeiro Carvalho",
    "Fernando Augusto Mendes",
    "Luciana Aparecida Barbosa",
    "Rafael Teixeira Moreira",
    "Mariana Duarte Cardoso",
    "Gustavo Henrique Araújo",
    "Tatiana Borges Monteiro",
    "Rodrigo Campos Freitas",
    "Vanessa Lopes Santana",
    "Marcelo Tavares Dias",
    "Renata Azevedo Correia",
    "Thiago Nascimento Moura",
    "Juliana Vieira Machado",
]


def cents_to_tiss_decimal(cents: int) -> str:
    value = (Decimal(cents) / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return f"{value:.2f}"


def _tag(prefix: str, name: str) -> str:
    if prefix:
        return f"{{{TISS_NS}}}{name}"
    return f"{{{TISS_NS}}}{name}"


def _sub(parent: ET.Element, name: str, text: str | None = None) -> ET.Element:
    elem = ET.SubElement(parent, f"{{{TISS_NS}}}{name}")
    if text is not None:
        elem.text = text
    return elem


def _serialize_tiss_xml(root: ET.Element, encoding: str, use_ans_prefix: bool) -> bytes:
    if use_ans_prefix:
        ET.register_namespace("ans", TISS_NS)
    else:
        ET.register_namespace("", TISS_NS)

    ET.indent(root, space="  ")
    xml_body = ET.tostring(root, encoding="unicode")
    if encoding.upper() == "ISO-8859-1":
        xml_body = sanitize_latin1(xml_body)
        header = '<?xml version="1.0" encoding="ISO-8859-1"?>\n'
        return (header + xml_body + "\n").encode("iso-8859-1")
    header = '<?xml version="1.0" encoding="UTF-8"?>\n'
    return (header + xml_body + "\n").encode("utf-8")


def _write_tuss_csv(output_dir: Path) -> Path:
    csv_path = output_dir / "tabela_tuss_acordada.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["tuss_code", "description", "agreed_price_brl"])
        for code, desc, cents in TUSS_CATALOG:
            writer.writerow([code, desc, cents_to_tiss_decimal(cents)])
    return csv_path


def _build_october_spsadt_pair(
    output_dir: Path, today: dt.date
) -> dict[str, int]:
    """Build 25 SP/SADT guides (ISO-8859-1, ans: prefix) and return with 13 paid, 6 explicit glosas, 3 TUSS underpaid, 3 omitted."""
    ans_code = "326305"
    batch_number = "LOTE-202610-01"
    return_protocol = "PROT-326305-202610"
    sent_date = today - dt.timedelta(days=34)
    statement_date = today - dt.timedelta(days=26)

    paid_guide_specs = [
        ("40901106", 1),
        ("41101014", 1),
        ("50000470", 2),
        ("40805018", 1),
        ("40901122", 1),
        ("41001010", 1),
        ("40201082", 1),
        ("40101010", 1),
        ("20104090", 1),
        ("30101239", 1),
        ("40304361", 2),
        ("40301630", 1),
        ("50000470", 1),
    ]

    explicit_specs = [
        # (tuss_code, qty, paid_cents, glosa_code, glosa_desc)
        ("41101014", 1, 0, "1401", "Procedimento não autorizado"),
        ("40901122", 1, 25000, "1801", "Valor do procedimento superior ao valor contratado"),
        ("40201120", 1, 0, "1006", "Atendimento realizado fora da vigência do contrato do beneficiário"),
        ("41001010", 1, 0, "2004", "Ausência de assinatura do beneficiário ou profissional"),
        ("50000470", 2, 22000, "1702", "Cobrança de procedimento em duplicidade"),
        ("40201082", 1, 0, "1205", "Código do prestador inválido"),
    ]

    underpaid_specs = [
        # (tuss_code, qty, paid_cents) - valorGlosa=0.00 and no motivosGlosa
        ("40901106", 1, 30000),  # agreed 380.00, paid 300.00 -> diff 80.00
        ("41101014", 1, 68000),  # agreed 850.00, paid 680.00 -> diff 170.00
        ("20104090", 1, 24000),  # agreed 310.00, paid 240.00 -> diff 70.00
    ]

    omitted_specs = [
        ("40201120", 1),  # 720.00
        ("41101014", 1),  # 850.00
        ("40901122", 1),  # 420.00
    ]

    all_guides: list[dict[str, object]] = []
    idx = 0
    for tuss_code, qty in paid_guide_specs:
        idx += 1
        desc, unit_cents = TUSS_BY_CODE[tuss_code]
        total_cents = unit_cents * qty
        all_guides.append(
            {
                "kind": "PAID",
                "guide_num": f"202610{idx:05d}",
                "op_guide": f"OP-326305-{1000 + idx}",
                "password": f"AUT-2026-{8800 + idx}",
                "card": f"00326305{idx:06d}",
                "name": BENEFICIARIES[idx - 1],
                "exec_date": (sent_date - dt.timedelta(days=(idx % 5) + 1)).isoformat(),
                "tuss_code": tuss_code,
                "desc": desc,
                "qty": qty,
                "unit_cents": unit_cents,
                "total_cents": total_cents,
                "paid_cents": total_cents,
                "declared_glosa_cents": 0,
                "glosa_code": None,
                "glosa_desc": None,
            }
        )

    for tuss_code, qty, paid_cents, glosa_code, glosa_desc in explicit_specs:
        idx += 1
        desc, unit_cents = TUSS_BY_CODE[tuss_code]
        total_cents = unit_cents * qty
        all_guides.append(
            {
                "kind": "EXPLICIT",
                "guide_num": f"202610{idx:05d}",
                "op_guide": f"OP-326305-{1000 + idx}",
                "password": f"AUT-2026-{8800 + idx}",
                "card": f"00326305{idx:06d}",
                "name": BENEFICIARIES[idx - 1],
                "exec_date": (sent_date - dt.timedelta(days=(idx % 4) + 1)).isoformat(),
                "tuss_code": tuss_code,
                "desc": desc,
                "qty": qty,
                "unit_cents": unit_cents,
                "total_cents": total_cents,
                "paid_cents": paid_cents,
                "declared_glosa_cents": total_cents - paid_cents,
                "glosa_code": glosa_code,
                "glosa_desc": glosa_desc,
            }
        )

    for tuss_code, qty, paid_cents in underpaid_specs:
        idx += 1
        desc, unit_cents = TUSS_BY_CODE[tuss_code]
        total_cents = unit_cents * qty
        all_guides.append(
            {
                "kind": "UNDERPAID",
                "guide_num": f"202610{idx:05d}",
                "op_guide": f"OP-326305-{1000 + idx}",
                "password": f"AUT-2026-{8800 + idx}",
                "card": f"00326305{idx:06d}",
                "name": BENEFICIARIES[idx - 1],
                "exec_date": (sent_date - dt.timedelta(days=(idx % 4) + 1)).isoformat(),
                "tuss_code": tuss_code,
                "desc": desc,
                "qty": qty,
                "unit_cents": unit_cents,
                "total_cents": total_cents,
                "paid_cents": paid_cents,
                "declared_glosa_cents": 0,
                "glosa_code": None,
                "glosa_desc": None,
            }
        )

    for tuss_code, qty in omitted_specs:
        idx += 1
        desc, unit_cents = TUSS_BY_CODE[tuss_code]
        total_cents = unit_cents * qty
        all_guides.append(
            {
                "kind": "OMITTED",
                "guide_num": f"202610{idx:05d}",
                "op_guide": f"OP-326305-{1000 + idx}",
                "password": f"AUT-2026-{8800 + idx}",
                "card": f"00326305{idx:06d}",
                "name": BENEFICIARIES[idx - 1],
                "exec_date": (sent_date - dt.timedelta(days=(idx % 4) + 1)).isoformat(),
                "tuss_code": tuss_code,
                "desc": desc,
                "qty": qty,
                "unit_cents": unit_cents,
                "total_cents": total_cents,
                "paid_cents": 0,
                "declared_glosa_cents": 0,
                "glosa_code": None,
                "glosa_desc": None,
            }
        )

    # Build Envio XML (ISO-8859-1, ans: prefix)
    envio_root = ET.Element(f"{{{TISS_NS}}}mensagemTISS")
    cab = _sub(envio_root, "cabecalho")
    ident = _sub(cab, "identificacaoTransacao")
    _sub(ident, "tipoTransacao", "ENVIO_LOTE_GUIAS")
    _sub(ident, "sequencialTransacao", "101")
    _sub(ident, "dataRegistroTransacao", sent_date.isoformat())
    _sub(ident, "horaRegistroTransacao", "09:15:00")
    orig = _sub(cab, "origem")
    id_prest = _sub(orig, "identificacaoPrestador")
    _sub(id_prest, "CNPJ", CLINIC_CNPJ)
    dest = _sub(cab, "destino")
    _sub(dest, "registroANS", ans_code)
    _sub(cab, "Padrao", "4.01.00")

    ppo = _sub(envio_root, "prestadorParaOperadora")
    lote = _sub(ppo, "loteGuias")
    _sub(lote, "numeroLote", batch_number)
    guias_tiss = _sub(lote, "guiasTISS")

    total_billed_cents = 0
    for g in all_guides:
        total_billed_cents += int(g["total_cents"])  # type: ignore[arg-type]
        guia = _sub(guias_tiss, "guiaSP-SADT")
        cab_g = _sub(guia, "cabecalhoGuia")
        _sub(cab_g, "registroANS", ans_code)
        _sub(cab_g, "numeroGuiaPrestador", str(g["guide_num"]))
        auth = _sub(guia, "dadosAutorizacao")
        _sub(auth, "numeroGuiaOperadora", str(g["op_guide"]))
        _sub(auth, "dataAutorizacao", str(g["exec_date"]))
        _sub(auth, "senha", str(g["password"]))
        ben = _sub(guia, "dadosBeneficiario")
        _sub(ben, "numeroCarteira", str(g["card"]))
        _sub(ben, "nomeBeneficiario", str(g["name"]))
        atend = _sub(guia, "dadosAtendimento")
        _sub(atend, "tipoAtendimento", "05")
        _sub(atend, "dataAtendimento", str(g["exec_date"]))
        procs = _sub(guia, "procedimentosExecutados")
        proc_exec = _sub(procs, "procedimentoExecutado")
        _sub(proc_exec, "sequencialItem", "1")
        _sub(proc_exec, "dataExecucao", str(g["exec_date"]))
        proc = _sub(proc_exec, "procedimento")
        _sub(proc, "codigoTabela", "22")
        _sub(proc, "codigoProcedimento", str(g["tuss_code"]))
        _sub(proc, "descricaoProcedimento", str(g["desc"]))
        _sub(proc_exec, "quantidadeExecutada", str(g["qty"]))
        _sub(proc_exec, "valorUnitario", cents_to_tiss_decimal(int(g["unit_cents"])))  # type: ignore[arg-type]
        _sub(proc_exec, "valorTotal", cents_to_tiss_decimal(int(g["total_cents"])))  # type: ignore[arg-type]
        vt = _sub(guia, "valorTotal")
        _sub(vt, "valorTotalGeral", cents_to_tiss_decimal(int(g["total_cents"])))  # type: ignore[arg-type]

    epilogo = _sub(envio_root, "epilogo")
    _sub(epilogo, "hash", compute_tiss_epilogo_hash(envio_root))

    envio_bytes = _serialize_tiss_xml(envio_root, encoding="ISO-8859-1", use_ans_prefix=True)
    (output_dir / "lote_envio_spsadt_outubro.xml").write_bytes(envio_bytes)

    # Build Retorno XML (ISO-8859-1, ans: prefix) - excluding OMITTED guides
    ret_root = ET.Element(f"{{{TISS_NS}}}mensagemTISS")
    cab_r = _sub(ret_root, "cabecalho")
    ident_r = _sub(cab_r, "identificacaoTransacao")
    _sub(ident_r, "tipoTransacao", "DEMONSTRATIVO_ANALISE_CONTA")
    _sub(ident_r, "sequencialTransacao", "102")
    _sub(ident_r, "dataRegistroTransacao", statement_date.isoformat())
    _sub(ident_r, "horaRegistroTransacao", "14:30:00")
    orig_r = _sub(cab_r, "origem")
    _sub(orig_r, "registroANS", ans_code)
    dest_r = _sub(cab_r, "destino")
    id_prest_r = _sub(dest_r, "identificacaoPrestador")
    _sub(id_prest_r, "CNPJ", CLINIC_CNPJ)
    _sub(cab_r, "Padrao", "4.01.00")

    opp = _sub(ret_root, "operadoraParaPrestador")
    demos = _sub(opp, "demonstrativosRetorno")
    demo = _sub(demos, "demonstrativoAnaliseConta")
    cab_d = _sub(demo, "cabecalhoDemonstrativo")
    _sub(cab_d, "registroANS", ans_code)
    _sub(cab_d, "numeroDemonstrativo", return_protocol)
    _sub(cab_d, "dataEmissao", statement_date.isoformat())
    dados_conta = _sub(demo, "dadosConta")
    dados_prot = _sub(dados_conta, "dadosProtocolo")
    _sub(dados_prot, "numeroLotePrestador", batch_number)
    _sub(dados_prot, "numeroProtocolo", return_protocol)
    dados_guias = _sub(dados_prot, "dadosGuias")

    total_paid_cents = 0
    for g in all_guides:
        if g["kind"] == "OMITTED":
            continue
        total_paid_cents += int(g["paid_cents"])  # type: ignore[arg-type]
        dg = _sub(dados_guias, "dadosGuia")
        _sub(dg, "numeroGuiaPrestador", str(g["guide_num"]))
        _sub(dg, "numeroGuiaOperadora", str(g["op_guide"]))
        det = _sub(dg, "detalhesGuia")
        _sub(det, "sequencialItem", "1")
        _sub(det, "dataRealizacao", str(g["exec_date"]))
        proc_r = _sub(det, "procedimento")
        _sub(proc_r, "codigoTabela", "22")
        _sub(proc_r, "codigoProcedimento", str(g["tuss_code"]))
        _sub(proc_r, "descricaoProcedimento", str(g["desc"]))
        _sub(det, "valorInformado", cents_to_tiss_decimal(int(g["total_cents"])))  # type: ignore[arg-type]
        _sub(det, "qtdExecutada", str(g["qty"]))
        _sub(det, "valorLiberado", cents_to_tiss_decimal(int(g["paid_cents"])))  # type: ignore[arg-type]
        _sub(det, "valorGlosa", cents_to_tiss_decimal(int(g["declared_glosa_cents"])))  # type: ignore[arg-type]
        if g["glosa_code"]:
            motivos = _sub(det, "motivosGlosa")
            motivo = _sub(motivos, "motivoGlosa")
            _sub(motivo, "codigoGlosa", str(g["glosa_code"]))
            _sub(motivo, "descricaoGlosa", str(g["glosa_desc"]))

    epilogo_r = _sub(ret_root, "epilogo")
    _sub(epilogo_r, "hash", compute_tiss_epilogo_hash(ret_root))

    ret_bytes = _serialize_tiss_xml(ret_root, encoding="ISO-8859-1", use_ans_prefix=True)
    (output_dir / "demonstrativo_retorno_outubro.xml").write_bytes(ret_bytes)

    return {
        "total_billed_cents": total_billed_cents,
        "total_paid_cents": total_paid_cents,
        "total_glosa_cents": total_billed_cents - total_paid_cents,
    }


def _build_november_consulta_pair(
    output_dir: Path, today: dt.date
) -> dict[str, int]:
    """Build 12 Consulta guides (UTF-8, default namespace without ans: prefix) and return."""
    ans_code = "359017"
    batch_number = "LOTE-202611-02"
    return_protocol = "PROT-359017-202611"
    sent_date = today - dt.timedelta(days=16)
    statement_date = today - dt.timedelta(days=12)

    consulta_desc, consulta_cents = TUSS_BY_CODE["10101012"]

    # 6 paid full, 3 explicit glosa, 2 TUSS underpayment, 1 omitted
    outcomes = [
        ("PAID", consulta_cents, 0, None, None),
        ("PAID", consulta_cents, 0, None, None),
        ("PAID", consulta_cents, 0, None, None),
        ("PAID", consulta_cents, 0, None, None),
        ("PAID", consulta_cents, 0, None, None),
        ("PAID", consulta_cents, 0, None, None),
        ("EXPLICIT", 0, consulta_cents, "1006", "Atendimento realizado fora da vigência do contrato do beneficiário"),
        ("EXPLICIT", 0, consulta_cents, "2503", "Guia apresentada fora do prazo contratual"),
        ("EXPLICIT", 0, consulta_cents, "1401", "Procedimento não autorizado"),
        ("UNDERPAID", 13500, 0, None, None),
        ("UNDERPAID", 13500, 0, None, None),
        ("OMITTED", 0, 0, None, None),
    ]

    guides: list[dict[str, object]] = []
    for idx, (kind, paid_cents, decl_glosa, g_code, g_desc) in enumerate(outcomes, start=1):
        guides.append(
            {
                "kind": kind,
                "guide_num": f"202611{idx:05d}",
                "op_guide": f"OP-359017-{2000 + idx}",
                "password": f"MEDPLUS-{9900 + idx}",
                "card": f"00359017{idx:06d}",
                "name": BENEFICIARIES[(idx + 6) % len(BENEFICIARIES)],
                "exec_date": (sent_date - dt.timedelta(days=(idx % 3) + 1)).isoformat(),
                "tuss_code": "10101012",
                "desc": consulta_desc,
                "unit_cents": consulta_cents,
                "paid_cents": paid_cents,
                "declared_glosa_cents": decl_glosa,
                "glosa_code": g_code,
                "glosa_desc": g_desc,
            }
        )

    envio_root = ET.Element(f"{{{TISS_NS}}}mensagemTISS")
    cab = _sub(envio_root, "cabecalho")
    ident = _sub(cab, "identificacaoTransacao")
    _sub(ident, "tipoTransacao", "ENVIO_LOTE_GUIAS")
    _sub(ident, "sequencialTransacao", "201")
    _sub(ident, "dataRegistroTransacao", sent_date.isoformat())
    _sub(ident, "horaRegistroTransacao", "10:05:00")
    orig = _sub(cab, "origem")
    id_prest = _sub(orig, "identificacaoPrestador")
    _sub(id_prest, "CNPJ", CLINIC_CNPJ)
    dest = _sub(cab, "destino")
    _sub(dest, "registroANS", ans_code)
    _sub(cab, "Padrao", "4.01.00")

    ppo = _sub(envio_root, "prestadorParaOperadora")
    lote = _sub(ppo, "loteGuias")
    _sub(lote, "numeroLote", batch_number)
    guias_tiss = _sub(lote, "guiasTISS")

    total_billed_cents = 0
    for g in guides:
        total_billed_cents += consulta_cents
        guia = _sub(guias_tiss, "guiaConsulta")
        cab_c = _sub(guia, "cabecalhoConsulta")
        _sub(cab_c, "registroANS", ans_code)
        _sub(cab_c, "numeroGuiaPrestador", str(g["guide_num"]))
        _sub(guia, "numeroGuiaOperadora", str(g["op_guide"]))
        _sub(guia, "senha", str(g["password"]))
        ben = _sub(guia, "dadosBeneficiario")
        _sub(ben, "numeroCarteira", str(g["card"]))
        _sub(ben, "nomeBeneficiario", str(g["name"]))
        atend = _sub(guia, "dadosAtendimento")
        _sub(atend, "dataAtendimento", str(g["exec_date"]))
        _sub(atend, "tipoConsulta", "1")
        proc = _sub(atend, "procedimento")
        _sub(proc, "codigoTabela", "22")
        _sub(proc, "codigoProcedimento", str(g["tuss_code"]))
        _sub(proc, "descricaoProcedimento", str(g["desc"]))
        _sub(proc, "valorProcedimento", cents_to_tiss_decimal(consulta_cents))

    epilogo = _sub(envio_root, "epilogo")
    _sub(epilogo, "hash", compute_tiss_epilogo_hash(envio_root))

    envio_bytes = _serialize_tiss_xml(envio_root, encoding="UTF-8", use_ans_prefix=False)
    (output_dir / "lote_envio_consultas_novembro.xml").write_bytes(envio_bytes)

    ret_root = ET.Element(f"{{{TISS_NS}}}mensagemTISS")
    cab_r = _sub(ret_root, "cabecalho")
    ident_r = _sub(cab_r, "identificacaoTransacao")
    _sub(ident_r, "tipoTransacao", "DEMONSTRATIVO_ANALISE_CONTA")
    _sub(ident_r, "sequencialTransacao", "202")
    _sub(ident_r, "dataRegistroTransacao", statement_date.isoformat())
    _sub(ident_r, "horaRegistroTransacao", "16:20:00")
    orig_r = _sub(cab_r, "origem")
    _sub(orig_r, "registroANS", ans_code)
    dest_r = _sub(cab_r, "destino")
    id_prest_r = _sub(dest_r, "identificacaoPrestador")
    _sub(id_prest_r, "CNPJ", CLINIC_CNPJ)
    _sub(cab_r, "Padrao", "4.01.00")

    opp = _sub(ret_root, "operadoraParaPrestador")
    demos = _sub(opp, "demonstrativosRetorno")
    demo = _sub(demos, "demonstrativoAnaliseConta")
    cab_d = _sub(demo, "cabecalhoDemonstrativo")
    _sub(cab_d, "registroANS", ans_code)
    _sub(cab_d, "numeroDemonstrativo", return_protocol)
    _sub(cab_d, "dataEmissao", statement_date.isoformat())
    dados_conta = _sub(demo, "dadosConta")
    dados_prot = _sub(dados_conta, "dadosProtocolo")
    _sub(dados_prot, "numeroLotePrestador", batch_number)
    _sub(dados_prot, "numeroProtocolo", return_protocol)
    dados_guias = _sub(dados_prot, "dadosGuias")

    total_paid_cents = 0
    for g in guides:
        if g["kind"] == "OMITTED":
            continue
        total_paid_cents += int(g["paid_cents"])  # type: ignore[arg-type]
        dg = _sub(dados_guias, "dadosGuia")
        _sub(dg, "numeroGuiaPrestador", str(g["guide_num"]))
        _sub(dg, "numeroGuiaOperadora", str(g["op_guide"]))
        det = _sub(dg, "detalhesGuia")
        _sub(det, "sequencialItem", "1")
        _sub(det, "dataRealizacao", str(g["exec_date"]))
        proc_r = _sub(det, "procedimento")
        _sub(proc_r, "codigoTabela", "22")
        _sub(proc_r, "codigoProcedimento", str(g["tuss_code"]))
        _sub(proc_r, "descricaoProcedimento", str(g["desc"]))
        _sub(det, "valorInformado", cents_to_tiss_decimal(consulta_cents))
        _sub(det, "qtdExecutada", "1")
        _sub(det, "valorLiberado", cents_to_tiss_decimal(int(g["paid_cents"])))  # type: ignore[arg-type]
        _sub(det, "valorGlosa", cents_to_tiss_decimal(int(g["declared_glosa_cents"])))  # type: ignore[arg-type]
        if g["glosa_code"]:
            motivos = _sub(det, "motivosGlosa")
            motivo = _sub(motivos, "motivoGlosa")
            _sub(motivo, "codigoGlosa", str(g["glosa_code"]))
            _sub(motivo, "descricaoGlosa", str(g["glosa_desc"]))

    epilogo_r = _sub(ret_root, "epilogo")
    _sub(epilogo_r, "hash", compute_tiss_epilogo_hash(ret_root))

    ret_bytes = _serialize_tiss_xml(ret_root, encoding="UTF-8", use_ans_prefix=False)
    (output_dir / "demonstrativo_retorno_novembro.xml").write_bytes(ret_bytes)

    return {
        "total_billed_cents": total_billed_cents,
        "total_paid_cents": total_paid_cents,
        "total_glosa_cents": total_billed_cents - total_paid_cents,
    }


def generate_all_fixtures(
    output_dir: Path | None = None,
    reference_date: dt.date | None = None,
) -> dict[str, object]:
    target_dir = output_dir or (REPO_ROOT / "sample_tiss")
    target_dir.mkdir(parents=True, exist_ok=True)
    today = reference_date or dt.date.today()

    csv_path = _write_tuss_csv(target_dir)
    oct_summary = _build_october_spsadt_pair(target_dir, today)
    nov_summary = _build_november_consulta_pair(target_dir, today)

    return {
        "output_dir": str(target_dir),
        "csv_path": str(csv_path),
        "october": oct_summary,
        "november": nov_summary,
    }


if __name__ == "__main__":
    summary = generate_all_fixtures()
    print("Generated TISS fixtures:", summary)
