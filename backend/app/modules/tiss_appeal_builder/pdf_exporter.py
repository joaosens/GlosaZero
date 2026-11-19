from __future__ import annotations

from typing import Literal

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from app.config import Settings
from app.models.entities import AppealBatch, BilledGuide, BilledItem, GlosaItem, HealthInsurer
from app.modules.ans_catalog.table38_rules import format_cents_brl
from app.modules.tiss_appeal_builder.epilogo_hash import sanitize_latin1


class _AppealMirrorPDF(FPDF):
    def __init__(self, settings: Settings, appeal_batch: AppealBatch) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self._settings = settings
        self._appeal_batch = appeal_batch
        self.set_auto_page_break(auto=True, margin=18)

    def header(self) -> None:
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(15, 23, 42)
        self.cell(
            0,
            6,
            sanitize_latin1(
                f"GlosaZero | Espelho Tecnico de Recurso & Notificacao ANS - Lote #{self._appeal_batch.appeal_lot_number}"
            ),
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(71, 85, 105)
        self.cell(
            0,
            5,
            sanitize_latin1(
                f"{self._settings.CLINIC_NAME} | CNES: {self._settings.CLINIC_CNES} | CNPJ: {self._settings.CLINIC_CNPJ}"
            ),
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        self.set_draw_color(203, 213, 225)
        self.line(10, self.get_y() + 1, 200, self.get_y() + 1)
        self.ln(4)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(100, 116, 139)
        self.cell(
            0,
            6,
            sanitize_latin1(
                f"Padrao TISS v4.01.00 / v3.05.00 | Hash XML: {self._appeal_batch.tiss_epilogo_hash} | Pagina {self.page_no()}/{{nb}}"
            ),
            align="C",
        )


def _render_ans_formal_notice_page(
    pdf: _AppealMirrorPDF,
    *,
    appeal_batch: AppealBatch,
    insurer: HealthInsurer,
    items: list[tuple[GlosaItem, BilledGuide, BilledItem | None]],
    settings: Settings,
) -> None:
    """Append formal ANS extrajudicial payment & appeal demand notice page."""
    pdf.add_page()
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(
        0,
        9,
        sanitize_latin1(
            "MINUTA FORMAL DE NOTIFICACAO EXTRAJUDICIAL DE COBRANCA E RECURSO DE GLOSA (ANS)"
        ),
        border=1,
        fill=True,
        align="C",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(15, 23, 42)
    pdf.multi_cell(
        pdf.epw,
        5,
        sanitize_latin1(
            f"A: {insurer.name} (Registro ANS n. {insurer.ans_code} | CNPJ {insurer.cnpj})\n"
            f"Ref.: Contestacao Formal de Glosas / Demonstrativo Protocolo {appeal_batch.origin_protocol_number} "
            f"| Lote TISS n. {appeal_batch.appeal_lot_number}"
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(3)

    guide_nums = sorted({g.provider_guide_number for _, g, _ in items})
    guides_preview = ", ".join(guide_nums[:10])
    if len(guide_nums) > 10:
        guides_preview += f" (+{len(guide_nums) - 10} guias)"

    omitted_count = sum(1 for g_item, _, _ in items if g_item.glosa_category == "OMITTED_GUIDE")
    underpay_count = sum(1 for g_item, _, _ in items if g_item.glosa_category == "TUSS_UNDERPAYMENT")

    pdf.set_font("Helvetica", "", 9.2)
    pdf.set_text_color(30, 41, 59)
    paragraphs = [
        (
            f"1. OBJETO DA NOTIFICACAO: A prestadora {settings.CLINIC_NAME} (CNES {settings.CLINIC_CNES}, "
            f"CNPJ {settings.CLINIC_CNPJ}), regularmente credenciada junto a essa Operadora de Plano Privado de "
            f"Assistencia a Saude, vem, tempestivamente, apresentar RECURSO ADMINISTRATIVO DE GLOSA e NOTIFICACAO "
            f"FORMAL DE COBRANCA no valor liquido auditado de {format_cents_brl(appeal_batch.total_appealed_cents)}, "
            f"abrangendo {appeal_batch.items_count} item(ns) glosado(s) ou subfaturado(s) nas guias: {guides_preview}."
        ),
        (
            f"2. FUNDAMENTACAO REGULATORIA (LEI 9.656/98, LEI 13.003/14 E RN ANS 501/503/2022): "
            f"Os procedimentos ora cobrados foram devidamente executados conforme autorizacoes previas e tabelas "
            f"TUSS contratadas vigentes. Dos itens contestados, destacam-se {omitted_count} ocorrencia(s) de guias "
            f"omitidas no demonstrativo de retorno e {underpay_count} ocorrencia(s) de subpagamento abaixo da tabela "
            f"contratual, em violacao ao art. 17-A da Lei n. 9.656/1998 e as Resoluções Normativas da Agencia Nacional "
            f"de Saude Suplementar (RN ANS n. 501/2022 e RN ANS n. 503/2022 — Padrao TISS)."
        ),
        (
            f"3. INTEGRIDADE DIGITAL TISS (EPILOGO MD5): O presente dossie acompanha o arquivo eletronico oficial "
            f"loteRecursoGlosa_{appeal_batch.appeal_lot_number}.xml em conformidade com o Componente de Comunicacao TISS, "
            f"autenticado pelo hash criptografico MD5 de epilogo: {appeal_batch.tiss_epilogo_hash}."
        ),
        (
            "4. REQUERIMENTO E PRAZO PEREMPTORIO: Requer-se o reprocessamento integral das guias e a liquidacao "
            f"financeira da quantia devida de {format_cents_brl(appeal_batch.total_appealed_cents)} no primeiro ciclo "
            "de pagamento subsequente ao prazo legal de analise de recurso, sob pena de aplicacao de encargos moratorios "
            "(arts. 389, 395 e 406 do Codigo Civil), comunicacao formal de descumprimento contratual a Diretoria de "
            "Desenvolvimento Setorial da ANS (DIDES/NIP) e cobranca judicial do titulo."
        ),
    ]
    for p in paragraphs:
        pdf.multi_cell(pdf.epw, 5, sanitize_latin1(p), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(2.5)

    pdf.ln(6)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        0,
        5,
        sanitize_latin1(
            f"Emitido eletronicamente em {appeal_batch.created_at.strftime('%d/%m/%Y')}."
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(10)
    y_sig = pdf.get_y()
    pdf.set_draw_color(100, 116, 139)
    pdf.line(15, y_sig, 95, y_sig)
    pdf.line(110, y_sig, 190, y_sig)
    pdf.set_xy(15, y_sig + 1.5)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.cell(80, 4.5, sanitize_latin1("Diretoria / Faturamento Prestador"), align="C")
    pdf.set_xy(110, y_sig + 1.5)
    pdf.cell(80, 4.5, sanitize_latin1("Protocolo / Recebimento Operadora ANS"), align="C")


def build_appeal_pdf_bytes(
    *,
    appeal_batch: AppealBatch,
    insurer: HealthInsurer,
    items: list[tuple[GlosaItem, BilledGuide, BilledItem | None]],
    settings: Settings,
    mode: Literal["full", "ans_notice"] = "full",
) -> bytes:
    """Generate analytical appeal mirror PDF and/or formal ANS demand notice via fpdf2."""
    pdf = _AppealMirrorPDF(settings=settings, appeal_batch=appeal_batch)
    pdf.alias_nb_pages()

    if mode == "ans_notice":
        _render_ans_formal_notice_page(
            pdf,
            appeal_batch=appeal_batch,
            insurer=insurer,
            items=items,
            settings=settings,
        )
        return bytes(pdf.output())

    pdf.add_page()

    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    box_top = pdf.get_y()
    pdf.rect(10, box_top, 190, 28, style="DF")

    pdf.set_xy(13, box_top + 2.5)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        95,
        5,
        sanitize_latin1(f"Operadora: {insurer.name} (ANS {insurer.ans_code})"),
    )
    pdf.cell(
        90,
        5,
        sanitize_latin1(f"Protocolo Origem: {appeal_batch.origin_protocol_number}"),
        align="R",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.set_x(13)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(51, 65, 85)
    pdf.cell(95, 5, sanitize_latin1(f"CNPJ Operadora: {insurer.cnpj}"))
    pdf.cell(
        90,
        5,
        sanitize_latin1(
            f"Emissao Lote: {appeal_batch.created_at.strftime('%Y-%m-%d %H:%M UTC')}"
        ),
        align="R",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.set_x(13)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(5, 150, 105)
    pdf.cell(
        95,
        6,
        sanitize_latin1(
            f"Total Recursado: {format_cents_brl(appeal_batch.total_appealed_cents)} ({appeal_batch.items_count} itens)"
        ),
    )
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(
        90,
        6,
        sanitize_latin1(f"Hash Epilogo MD5: {appeal_batch.tiss_epilogo_hash}"),
        align="R",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.set_xy(pdf.l_margin, box_top + 32)
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        6,
        "Detalhamento Analitico Guia a Guia e Justificativa Tecnica",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(1)

    for idx, (glosa, guide, billed_item) in enumerate(items, start=1):
        if pdf.get_y() > 245:
            pdf.add_page()

        tuss_code = billed_item.tuss_code if billed_item else "GUIA_OMISSA"
        proc_desc = (
            billed_item.procedure_description
            if billed_item
            else "Guia inteira omitida no demonstrativo"
        )
        senha = guide.authorization_password or "N/I"

        pdf.set_x(pdf.l_margin)
        pdf.set_fill_color(241, 245, 249)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(15, 23, 42)
        header_line = (
            f"#{idx} | Guia: {guide.provider_guide_number} | Senha: {senha} | "
            f"TUSS: {tuss_code} | Execucao: {guide.execution_date.isoformat()}"
        )
        pdf.cell(
            pdf.epw,
            6,
            sanitize_latin1(header_line),
            border=1,
            fill=True,
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )

        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(51, 65, 85)
        meta_line = (
            f"Beneficiario: {guide.beneficiary_name} (Carteira {guide.beneficiary_card}) | "
            f"Procedimento: {proc_desc}"
        )
        pdf.multi_cell(
            pdf.epw,
            4.5,
            sanitize_latin1(meta_line),
            border="LR",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )

        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_text_color(30, 41, 59)
        money_line = (
            f"Cod. ANS: {glosa.ans_glosa_code} ({glosa.ans_glosa_description}) | "
            f"Cobrado: {format_cents_brl(glosa.billed_cents)} | "
            f"Pago: {format_cents_brl(glosa.paid_cents)} | "
            f"Recursado: {format_cents_brl(glosa.glosa_cents)}"
        )
        pdf.multi_cell(
            pdf.epw,
            4.5,
            sanitize_latin1(money_line),
            border="LR",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )

        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(15, 23, 42)
        pdf.multi_cell(
            pdf.epw,
            4.5,
            sanitize_latin1(f"Justificativa: {glosa.custom_justification}"),
            border="LRB",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        pdf.ln(2.5)

    if pdf.get_y() > 250:
        pdf.add_page()
    pdf.ln(6)
    pdf.set_draw_color(100, 116, 139)
    y_sig = pdf.get_y() + 8
    pdf.line(15, y_sig, 105, y_sig)
    pdf.set_xy(15, y_sig + 1.5)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(51, 65, 85)
    pdf.cell(
        90,
        4.5,
        sanitize_latin1("Auditor Medico / Faturista Responsavel"),
        align="C",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_x(15)
    pdf.cell(
        90,
        4.5,
        sanitize_latin1(f"{settings.CLINIC_NAME} (CNES {settings.CLINIC_CNES})"),
        align="C",
    )

    _render_ans_formal_notice_page(
        pdf,
        appeal_batch=appeal_batch,
        insurer=insurer,
        items=items,
        settings=settings,
    )

    return bytes(pdf.output())
