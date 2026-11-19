from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Table38Rule:
    code: str
    description: str
    category_label: str
    reversibility_tier: str  # "ALTA" | "MEDIA" | "BAIXA"
    justification_template: str


def format_cents_brl(cents: int) -> str:
    """Format integer cents into BRL string without floating-point arithmetic."""
    sign = "-" if cents < 0 else ""
    abs_cents = abs(cents)
    reais, centavos = divmod(abs_cents, 100)
    reais_str = f"{reais:,}".replace(",", ".")
    return f"{sign}R$ {reais_str},{centavos:02d}"


TABLE_38_RULES: dict[str, Table38Rule] = {
    "1001": Table38Rule(
        code="1001",
        description="Número da carteira inválido",
        category_label="Elegibilidade",
        reversibility_tier="MEDIA",
        justification_template=(
            "Recurso referente à guia {numero_guia} (procedimento TUSS {codigo_tuss}, "
            "atendimento em {data_execucao}). O atendimento foi precedido de validação "
            "biométrica/eletrônica junto ao portal da operadora sob senha {senha_autorizacao}, "
            "com identificação válida do beneficiário no ato assistencial. Solicita-se "
            "revisão cadastral e liberação integral de {valor_glosado_brl}."
        ),
    ),
    "1006": Table38Rule(
        code="1006",
        description="Atendimento realizado fora da vigência do contrato do beneficiário",
        category_label="Elegibilidade / Vigência",
        reversibility_tier="ALTA",
        justification_template=(
            "Contestação de glosa na guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}). "
            "O procedimento contou com autorização prévia emitida pela própria operadora sob a "
            "senha {senha_autorizacao}, atestando elegibilidade ativa do beneficiário na data "
            "do atendimento. Conforme boa-fé objetiva e Súmula Normativa ANS, requer-se reversão "
            "integral da glosa de {valor_glosado_brl}."
        ),
    ),
    "1012": Table38Rule(
        code="1012",
        description="Beneficiário em período de carência para o procedimento",
        category_label="Elegibilidade / Carência",
        reversibility_tier="MEDIA",
        justification_template=(
            "Na guia {numero_guia} (TUSS {codigo_tuss}, realizado em {data_execucao}), o evento "
            "teve caráter de urgência/emergência clínica ou foi expressamente liberado pela senha "
            "{senha_autorizacao}. Requer-se afastamento da glosa de carência e pagamento de "
            "{valor_glosado_brl}."
        ),
    ),
    "1101": Table38Rule(
        code="1101",
        description="Quantidade de procedimentos acima da quantidade autorizada",
        category_label="Quantidade / Autorização",
        reversibility_tier="MEDIA",
        justification_template=(
            "Guia {numero_guia} (TUSS {codigo_tuss}, execução em {data_execucao}). As sessões/"
            "unidades executadas correspondem estritamente à prescrição médica e ao registro de "
            "execução assinado pelo beneficiário sob autorização {senha_autorizacao}. "
            "Solicita-se pagamento complementar de {valor_glosado_brl}."
        ),
    ),
    "1201": Table38Rule(
        code="1201",
        description="Atendimento sem cobertura contratual",
        category_label="Cobertura Assistencial",
        reversibility_tier="BAIXA",
        justification_template=(
            "Recurso técnico para a guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}). "
            "O procedimento consta no Rol de Procedimentos e Eventos em Saúde vigente da ANS "
            "e possui autorização prévia {senha_autorizacao}. Requer-se reanálise da auditoria "
            "médica e quitação de {valor_glosado_brl}."
        ),
    ),
    "1205": Table38Rule(
        code="1205",
        description="Código do prestador inválido",
        category_label="Cadastro do Prestador",
        reversibility_tier="ALTA",
        justification_template=(
            "Recurso administrativo referente à guia {numero_guia} (TUSS {codigo_tuss}, data "
            "{data_execucao}). O prestador encontra-se regularmente credenciado e ativo no "
            "cadastro da operadora (lote {numero_lote}), tratando-se de inconsistência de "
            "parametrização cadastral no processamento do demonstrativo {protocolo_retorno}. "
            "Requer-se o pagamento integral de {valor_glosado_brl}."
        ),
    ),
    "1301": Table38Rule(
        code="1301",
        description="Tipo de guia inválido para o procedimento",
        category_label="Preenchimento TISS",
        reversibility_tier="ALTA",
        justification_template=(
            "Na guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}), o faturamento "
            "observou o padrão TISS vigente da ANS para a modalidade assistencial executada e "
            "autorizada via senha {senha_autorizacao}. Solicita-se reprocessamento e liberação "
            "de {valor_glosado_brl}."
        ),
    ),
    "1401": Table38Rule(
        code="1401",
        description="Procedimento não autorizado",
        category_label="Autorização Prévia",
        reversibility_tier="ALTA",
        justification_template=(
            "Glosa improcedente na guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}). "
            "O item foi formalmente autorizado pela operadora antes da execução, conforme senha "
            "{senha_autorizacao} registrada no XML de envio do lote {numero_lote}. Requer-se "
            "reversão imediata e pagamento de {valor_glosado_brl}."
        ),
    ),
    "1405": Table38Rule(
        code="1405",
        description="Senha de autorização expirada na data do atendimento",
        category_label="Autorização / Validade",
        reversibility_tier="MEDIA",
        justification_template=(
            "Na guia {numero_guia} (TUSS {codigo_tuss}, execução em {data_execucao}), a senha "
            "{senha_autorizacao} foi emitida e validada no sistema autorizador dentro do "
            "intervalo operacional da solicitação médica. Solicita-se revalidação administrativa "
            "e pagamento de {valor_glosado_brl}."
        ),
    ),
    "1501": Table38Rule(
        code="1501",
        description="Ausência de pedido médico ou justificativa clínica",
        category_label="Documentação Clínica",
        reversibility_tier="ALTA",
        justification_template=(
            "Para a guia {numero_guia} (TUSS {codigo_tuss}, execução em {data_execucao}), "
            "anexamos cópia legível da solicitação médica assinada e carimbada pelo médico "
            "assistente, respaldando a autorização {senha_autorizacao}. Requer-se o pagamento "
            "de {valor_glosado_brl}."
        ),
    ),
    "1601": Table38Rule(
        code="1601",
        description="Procedimento incompatível com sexo ou idade do beneficiário",
        category_label="Auditoria Técnica",
        reversibility_tier="BAIXA",
        justification_template=(
            "Guia {numero_guia} (TUSS {codigo_tuss}, execução em {data_execucao}). O ato médico "
            "possui indicação clínica específica documentada em prontuário e autorizada via "
            "senha {senha_autorizacao}. Encaminha-se relatório médico para reversão de "
            "{valor_glosado_brl}."
        ),
    ),
    "1702": Table38Rule(
        code="1702",
        description="Cobrança de procedimento em duplicidade",
        category_label="Duplicidade / Lateralidade",
        reversibility_tier="MEDIA",
        justification_template=(
            "Na guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}), não há "
            "duplicidade de cobrança: trata-se de execuções distintas (sessões seriadas em "
            "horários distintos ou exames bilaterais/regiões anatômicas independentes), "
            "devidamente registradas sob senha {senha_autorizacao}. Solicita-se pagamento da "
            "diferença glosada de {valor_glosado_brl}."
        ),
    ),
    "1705": Table38Rule(
        code="1705",
        description="Procedimento já pago em outra guia ou protocolo",
        category_label="Duplicidade / Protocolo",
        reversibility_tier="BAIXA",
        justification_template=(
            "Guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}). Após conferência "
            "nos demonstrativos anteriores, o atendimento vinculado à senha {senha_autorizacao} "
            "não possui quitação prévia. Requer-se comprovação de pagamento ou liquidação de "
            "{valor_glosado_brl}."
        ),
    ),
    "1801": Table38Rule(
        code="1801",
        description="Valor do procedimento superior ao valor contratado",
        category_label="Tabela Contratual TUSS",
        reversibility_tier="ALTA",
        justification_template=(
            "Contestação tarifária na guia {numero_guia} (TUSS {codigo_tuss}, execução em "
            "{data_execucao}). O valor cobrado ({valor_cobrado_brl}) reflete fielmente a "
            "tabela TUSS contratada vigente ({valor_contratado_brl}), tendo a operadora "
            "liberado apenas {valor_pago_brl}. Requer-se complementação de {valor_glosado_brl}."
        ),
    ),
    "1804": Table38Rule(
        code="1804",
        description="Divergência de porte anestésico ou auxiliar cirúrgico",
        category_label="Tabela Contratual TUSS",
        reversibility_tier="MEDIA",
        justification_template=(
            "Na guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}), o porte aplicado "
            "corresponde ao código TUSS contratado ({valor_contratado_brl}). Solicita-se revisão "
            "do cálculo pela auditoria de contas e pagamento complementar de {valor_glosado_brl}."
        ),
    ),
    "2004": Table38Rule(
        code="2004",
        description="Ausência de assinatura do beneficiário ou profissional",
        category_label="Documentação / Assinatura",
        reversibility_tier="ALTA",
        justification_template=(
            "Guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}). Segue em anexo ao "
            "dossiê de recurso a cópia digitalizada da guia física devidamente assinada pelo "
            "beneficiário e pelo profissional executante, comprovando a efetiva realização do "
            "atendimento autorizado ({senha_autorizacao}). Requer-se pagamento de {valor_glosado_brl}."
        ),
    ),
    "2101": Table38Rule(
        code="2101",
        description="Ausência de laudo de exame complementar",
        category_label="Documentação Clínica",
        reversibility_tier="ALTA",
        justification_template=(
            "Guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}). O laudo técnico "
            "completo assinado pelo médico especialista segue anexado a este recurso, "
            "comprovando a entrega diagnóstica referente à senha {senha_autorizacao}. Solicita-se "
            "liberação de {valor_glosado_brl}."
        ),
    ),
    "2503": Table38Rule(
        code="2503",
        description="Guia apresentada fora do prazo contratual",
        category_label="Prazo de Apresentação",
        reversibility_tier="MEDIA",
        justification_template=(
            "Contestação de intempestividade na guia {numero_guia} (TUSS {codigo_tuss}, "
            "executada em {data_execucao}). O lote original {numero_lote} foi transmitido em "
            "{data_envio_lote}, dentro da janela contratual estipulada entre as partes, não "
            "cabendo penalização por atraso de processamento interno. Requer-se pagamento de "
            "{valor_glosado_brl}."
        ),
    ),
    "2601": Table38Rule(
        code="2601",
        description="Material ou medicamento incluso no pacote do procedimento",
        category_label="Insumos / Pacotes",
        reversibility_tier="BAIXA",
        justification_template=(
            "Na guia {numero_guia} (TUSS {codigo_tuss}, data {data_execucao}), o item cobrado "
            "não compõe taxa ou pacote básico contratado e possui comprovação de uso em folha "
            "de sala/prontuário. Solicita-se reanálise e quitação de {valor_glosado_brl}."
        ),
    ),
    "3099": Table38Rule(
        code="3099",
        description="Outras glosas administrativas / divergência de processamento",
        category_label="Administrativa",
        reversibility_tier="MEDIA",
        justification_template=(
            "Recurso referente à guia {numero_guia} (TUSS {codigo_tuss}, execução em {data_execucao}, "
            "demonstrativo {protocolo_retorno}). Não foi apontada justificativa técnica impeditiva "
            "para o item autorizado sob senha {senha_autorizacao}. Requer-se pagamento integral de "
            "{valor_glosado_brl}."
        ),
    ),
    "9901": Table38Rule(
        code="9901",
        description="Glosa Silenciosa / Guia Omissa no Demonstrativo de Análise de Conta",
        category_label="Guia Omissa (Silenciosa)",
        reversibility_tier="ALTA",
        justification_template=(
            "Notificação formal de guia omissa: a guia {numero_guia} (executada em {data_execucao}, "
            "senha de autorização {senha_autorizacao}, valor total cobrado {valor_cobrado_brl}) foi "
            "regularmente transmitida no lote {numero_lote} em {data_envio_lote}, porém não consta "
            "como paga nem glosada no demonstrativo {protocolo_retorno}. Exige-se processamento "
            "e pagamento integral de {valor_glosado_brl}."
        ),
    ),
    "9902": Table38Rule(
        code="9902",
        description="Divergência Tarifária TUSS / Subpagamento sem código de glosa",
        category_label="Divergência TUSS",
        reversibility_tier="ALTA",
        justification_template=(
            "Divergência silenciosa de tabela TUSS na guia {numero_guia} (TUSS {codigo_tuss}, "
            "execução em {data_execucao}). Embora o demonstrativo {protocolo_retorno} não tenha "
            "informado código de glosa, o valor liberado ({valor_pago_brl}) é inferior ao valor "
            "contratual vigente em tabela TUSS ({valor_contratado_brl}). Solicita-se "
            "complementação imediata da diferença de {valor_glosado_brl}."
        ),
    ),
}


def get_table38_rule(code: str, fallback_description: str | None = None) -> Table38Rule:
    normalized = (code or "").strip()
    if normalized in TABLE_38_RULES:
        return TABLE_38_RULES[normalized]
    desc = (fallback_description or "").strip() or f"Código de glosa ANS {normalized or '3099'}"
    return Table38Rule(
        code=normalized or "3099",
        description=desc,
        category_label="Tabela 38 ANS",
        reversibility_tier="MEDIA",
        justification_template=TABLE_38_RULES["3099"].justification_template,
    )


def build_justification(
    *,
    ans_glosa_code: str,
    numero_guia: str,
    senha_autorizacao: str | None,
    codigo_tuss: str,
    data_execucao: str,
    billed_cents: int,
    agreed_cents: int,
    paid_cents: int,
    glosa_cents: int,
    numero_lote: str,
    protocolo_retorno: str,
    data_envio_lote: str,
    fallback_description: str | None = None,
) -> tuple[Table38Rule, str]:
    rule = get_table38_rule(ans_glosa_code, fallback_description=fallback_description)
    # Elevate 1006 / 1401 to ALTA when authorization password is present; otherwise keep ALTA/MEDIA appropriately
    senha_text = (senha_autorizacao or "").strip() or "N/I (em conferência)"
    text = rule.justification_template.format(
        numero_guia=numero_guia,
        senha_autorizacao=senha_text,
        codigo_tuss=codigo_tuss,
        data_execucao=data_execucao,
        valor_cobrado_brl=format_cents_brl(billed_cents),
        valor_contratado_brl=format_cents_brl(agreed_cents),
        valor_pago_brl=format_cents_brl(paid_cents),
        valor_glosado_brl=format_cents_brl(glosa_cents),
        numero_lote=numero_lote,
        protocolo_retorno=protocolo_retorno,
        data_envio_lote=data_envio_lote,
    )
    return rule, text
