# AGENTS.md — GlosaZero (Deterministic TISS Medical Billing Auditor & Appeal Generator Blueprint)

## 0. Diretriz de Execução Autônoma (One-Shot Build)

Você é um Staff Software Engineer autônomo responsável por construir o MVP completo e funcional do **GlosaZero** (Motor Determinístico de Auditoria de Faturamento Médico no Padrão TISS/ANS, Detecção de Glosas Explícitas/Omissas e Gerador Automático de Lote XML + Dossiê PDF de Recurso de Glosa) de ponta a ponta, sem parar para pedir confirmações triviais.

### Regras Inegociáveis de Engenharia:

1. **Zero Ponto Flutuante (`float`) para Dinheiro:** Todos os valores monetários no backend, banco de dados e frontend DEVEM ser armazenados, somados e auditados como inteiros em **centavos** (`int` / `BIGINT`, ex: R\$ 345,80 = `34580`) ou `Decimal` com arredondamento explícito (`ROUND_HALF_UP`).

2. **Segurança XML Estrita e Zero Dependências C Frágeis:** Utilize `defusedxml.ElementTree` para todo parsing de entrada (bloqueando ataques XXE — *XML External Entity* e *Billion Laughs*) e `xml.etree.ElementTree` nativo do Python para serialização de saída. Não dependa de bibliotecas binárias externas que exijam compilação de cabeçalhos C do sistema operacional.

3. **Resiliência Total ao Padrão TISS Real (Namespaces & Encoding):** Operadoras brasileiras (Unimed, Bradesco Saúde, SulAmérica, Amil) exportam XMLs TISS tanto em `ISO-8859-1` (`latin-1`) quanto em `UTF-8`, usando prefixos variados (`ans:`, `tiss:`, `ns2:` ou default namespace `http://www.ans.gov.br/padroes/tiss/schemas`). O parser DEVE detectar o encoding pelo prólogo XML/bytes e normalizar os nomes locais das tags (*local-name*) independentemente do prefixo.

4. **Cálculo Oficial do Hash TISS no Epílogo:** Todo XML de Recurso de Glosa gerado (`loteRecursoGlosa`) DEVE calcular e preencher a tag `<ans:epilogo><ans:hash>` exatamente conforme a regra normativa da ANS (hash `MD5` hexadecimal minúsculo sobre a concatenação contínua do conteúdo textual de todas as tags-folha dentro de `<ans:cabecalho>` e `<ans:prestadorParaOperadora>` codificada em `ISO-8859-1`).

5. **Execução Offline-Ready (Zero Bloqueio de Credenciais):** Configure o banco padrão para rodar imediatamente via **SQLite local** (`sqlite:///./glosazero.db`) na ausência de `DATABASE_URL`, mantendo compatibilidade 100% transparente com PostgreSQL via SQLModel.

6. **Zero Placeholders:** É proibido deixar `TODO`, `FIXME`, `pass`, funções vazias ou rotas mockadas. Rode a suíte `pytest` e o `npm run build` ao final de cada fase antes de avançar.

7. **Identidade Visual & Design System Híbrido Sens Labs (Proibido Template Genérico):** É estritamente proibido desfazer, sobrescrever ou substituir o Design System da **Sens Labs** por estética genérica de template Tailwind/MUI (`rounded-xl`, `rounded-2xl`, `rounded-full` ou paleta `indigo`/`blue` padrão). Qualquer manutenção ou refatoração de frontend DEVE preservar os tokens de `tailwind.config.js` / `tailwind.config.ts` e `globals.css`, o monograma hexagonal oficial `SL` e a estratégia híbrida:
   * **Portão de Entrada (`AuthLayout.tsx`, `/login` e modais de auth/paywall em `AuthPaywallContext.tsx`):** 100% Dark Mode Sens Labs (`obsidian #121214`, `graphite #18181b`, `elevated #1e1e22`, `steel #71717a`, `titanium #a1a1aa`, `silver #e4e4e7`, `ice #fafafa`, fundo `bg-blueprint-grid`, hairline metálico superior e corner brackets técnicos).
   * **Chão de Fábrica (`DashboardLayout.tsx`, `Navbar.tsx` e Painéis de Auditoria):** Light Mode B2B de alta legibilidade (`bg-slate-50`, superfícies frias `bg-zinc-100`, cards `bg-white border-slate-200`, ações primárias em `bg-obsidian text-ice hover:bg-graphite`), geometria seca e afiada (`rounded-md` e `rounded-sm`), tipografia técnica (`font-display` *Space Grotesk* em títulos, `font-sans` *Inter* em tabelas/corpo, `font-mono tabular-nums` *JetBrains Mono* em códigos TUSS, ANS, guias, hashes MD5 e valores em R\$) e badges de status/SLA dessaturados (`emerald-50/75 border-emerald-300/80 text-emerald-800`, `amber-50/75 border-amber-300/80 text-amber-800`, `rose-50/75 border-rose-300/80 text-rose-800`).

## 1. Visão do Produto & Core Loop

Clínicas médicas, laboratórios de imagem, clínicas de oncologia/terapia ABA e hospitais-dia que faturam entre R\$ 100 mil e R$ 800 mil/mês perdem de $5\%$ a $12\%$ do faturamento líquido em glosas administrativas, cortes parciais de tabela TUSS e "glosas silenciosas" (guias inteiras enviadas no lote que simplesmente somem no demonstrativo da operadora). O faturamento perde os prazos contratuais de contestação ($30$ a $60$ dias) por não conseguir cruzar os XMLs na mão nem montar o XML oficial de `guiaRecursoGlosa`.

**Fluxo Ponta a Ponta:**

1. A clínica cadastra suas **Operadoras de Saúde** (Registro ANS de 6 dígitos, nome, prazo contratual de recurso em dias) e importa/edita sua **Tabela TUSS Contratada** (código TUSS de 8 dígitos e valor acordado em centavos por operadora).

2. O faturista faz upload do **XML de Envio de Faturamento (`loteGuias` — Consulta ou SP/SADT)** e do respectivo **XML de Retorno da Operadora (`demonstrativoAnaliseConta`)**.

3. O motor cruza determinísticamente cada guia e cada procedimento realizado (`numeroGuiaPrestador` + `codigoProcedimento` + sequencial), classificando 4 tipos de perda financeira:

   * **Glosa Explícita (Tabela 38 ANS):** Operadora negou total ou parcialmente informando código ANS (ex: `1006`, `1401`, `1801`, `2004`).

   * **Glosa Silenciosa (Guia Omissa):** Guia presente no protocolo/lote enviado que não consta paga nem glosada no demonstrativo de retorno.

   * **Divergência Tarifária TUSS:** Operadora liberou sem código de glosa, mas pagou valor unitário menor que a tabela contratada vigente.

   * **Glosa Fora de Prazo / Prescrita:** Sinalização de risco iminente por contagem regressiva de SLA.

4. Na **Mesa de Recursos**, o sistema sugere automaticamente a justificativa técnica fundamentada com base no código da Tabela 38 da ANS, permite ajuste fino do faturista e exporta com 1 clique:

   * **Arquivo XML Oficial TISS v4.01.00 (`loteRecursoGlosa.xml`)** validado com `<ans:hash>` pronto para upload no portal da operadora.

   * **Espelho Técnico de Recurso em PDF (`fpdf2`)** assinado/protocolado para envio documental anexo.

## 2. Stack Técnica & Estrutura do Monorepo

* **Backend:** Python 3.11+, FastAPI, SQLModel (SQLAlchemy + Pydantic v2), `defusedxml`, `fpdf2` (geração pura de PDF em memória), `python-multipart`, Pytest, `httpx`.

* **Frontend:** Next.js 14+ (App Router), TypeScript estrito, Tailwind CSS, Lucide React.

* **Banco de Dados:** SQLite local por padrão (`DATABASE_URL=sqlite:///./glosazero.db`), compatível com PostgreSQL.

### Árvore de Diretórios Obrigatória

```
glosa-zero/
├── AGENTS.md
├── Makefile
├── docker-compose.yml
├── scripts/
│   └── generate_tiss_fixtures.py       # Gerador de XMLs TISS autênticos (Envio SP/SADT + Consulta, Retorno com glosas reais e omissões, CSV TUSS)
├── sample_tiss/                        # Arquivos XML (ISO-8859-1 e UTF-8) e CSV gerados pelo script para testes E2E e demo
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py                     # Entrypoint FastAPI + CORS + Startup Seed automático
│   │   ├── config.py                   # Pydantic Settings (DATABASE_URL, CLINIC_CNES, CLINIC_CNPJ)
│   │   ├── db.py                       # Engine SQLModel + Session dependency
│   │   ├── seed.py                     # Popula Operadoras, Tabela 38 ANS, Tabela TUSS e processa sample_tiss/ no primeiro boot
│   │   ├── models/
│   │   │   └── entities.py             # Tabelas: HealthInsurer, TussPriceRule, BillingBatch, BilledGuide, BilledItem, GlosaItem, AppealBatch
│   │   ├── schemas/
│   │   │   └── api.py                  # Contratos Pydantic v2 estritos
│   │   ├── modules/
│   │   │   ├── ans_catalog/            # Dicionário determinístico da Tabela 38 ANS ( códigos, categorias, chance de reversão e templates de recurso )
│   │   │   │   └── table38_rules.py
│   │   │   ├── tiss_ingestor/          # Parser seguro defusedxml, detecção ISO-8859-1/UTF-8, extrator de loteGuias e demonstrativoAnaliseConta
│   │   │   │   ├── xml_utils.py
│   │   │   │   ├── parser_envio.py
│   │   │   │   └── parser_retorno.py
│   │   │   ├── glosa_auditor/          # Motor matemático de conciliação em centavos, detecção de guias omissas e cálculo de SLA/urgência
│   │   │   │   └── reconciler.py
│   │   │   └── tiss_appeal_builder/    # Construtor XML TISS v4.01.00 (loteRecursoGlosa) + Cálculo MD5 Epílogo ANS + Gerador PDF (fpdf2)
│   │   │       ├── xml_exporter.py
│   │   │       ├── epilogo_hash.py
│   │   │       └── pdf_exporter.py
│   │   └── api/
│   │       ├── routes_insurers.py      # CRUD de Operadoras (Registro ANS, SLA) e importação/edição de Tabela TUSS contratada
│   │       ├── routes_tiss_upload.py   # Upload de XMLs de Envio (loteGuias) e Retorno (demonstrativoAnaliseConta)
│   │       ├── routes_glosas.py        # Dashboard financeiro, fila priorizada por SLA/valor, edição de justificativa e status
│   │       └── routes_appeals.py       # Fechamento de Lote de Recurso + Download XML TISS Oficial e Espelho PDF
│   └── tests/
│       ├── test_epilogo_hash.py
│       ├── test_tiss_parsers.py
│       ├── test_glosa_reconciler.py
│       └── test_e2e_appeal_flow.py
└── frontend/
    ├── package.json
    ├── tsconfig.json
    ├── next.config.mjs
    ├── tailwind.config.js
    ├── tailwind.config.ts
    └── src/
        ├── app/
        │   ├── globals.css
        │   ├── layout.tsx
        │   ├── login/page.tsx          # Portão de Entrada (AuthLayout Dark Mode Sens Labs)
        │   ├── page.tsx                # Dashboard CFO/Faturamento: Receita Faturada vs. Glosada, R$ em Risco < 7 dias, Ranking de Operadoras
        │   ├── upload/page.tsx         # Central de Conciliação TISS (Upload pareado de XML Envio + XML Retorno + Simulador 1-Clique)
        │   ├── glosas/page.tsx         # Mesa de Recursos: Seleção em lote, Editor assistido Tabela 38 ANS, Filtro por SLA e Geração de Lote
        │   ├── appeals/page.tsx        # Histórico de Lotes de Recurso Gerados (Download XML TISS + Espelho PDF + Baixa de Deferimento)
        │   └── insurers/page.tsx       # Cadastro de Convênios (Registro ANS, Prazos) e Tabela de Preços TUSS
        ├── components/
        │   ├── AuthLayout.tsx          # Shell Dark Mode Sens Labs para Login/Portão de Entrada
        │   ├── DashboardLayout.tsx     # Shell Light Mode "Chão de Fábrica" com monograma SL, cantos secos e superfícies zinc/slate
        │   ├── TissXmlDropzone.tsx     # Validação instantânea no cliente (checa raiz mensagemTISS e identifica Envio vs. Demonstrativo)
        │   ├── SlaCountdownBadge.tsx   # Semáforo de prescrição (Crítico <= 5 dias, Atenção <= 15 dias, No Prazo, Prescrito)
        │   ├── AppealJustificationModal.tsx
        │   └── InsurerLeakageChart.tsx # Barras horizontais comparando % de glosa por convênio
        └── lib/
            ├── api.ts                  # Cliente HTTP tipado para FastAPI
            └── money.ts                # Formatadores determinísticos: centavos -> BRL ("R$ 12.450,00") e bps -> "%"

```

## 3. Modelagem Matemática, Padrão TISS ANS & Banco de Dados

### 3.1 Equações de Conciliação e Priorização Financeira

1. **Aritmética Estrita por Procedimento (`BilledItem`):**
   Para cada item enviado na guia com quantidade inteira $Q \ge 1$, valor unitário faturado $V_{\text{unit\_env}} \in \mathbb{Z}_{\ge 0}$ (em centavos) e valor unitário contratado na tabela TUSS $V_{\text{tuss}} \in \mathbb{Z}_{\ge 0}$:

   $$
   V_{\text{faturado}} = Q \times V_{\text{unit\_env}}
   $$

   Ao cruzar com o `demonstrativoAnaliseConta`, obtém-se o valor efetivamente pago $V_{\text{pago}}$ e o valor glosado declarado pela operadora $V_{\text{glosa\_decl}}$. A perda financeira auditada real em centavos ($\Delta_{\text{glosa}}$) é:

   $$
   \Delta_{\text{glosa}} = \max\left(0, \; V_{\text{faturado}} - V_{\text{pago}}\right)
   $$

   * Se a guia enviada não existir no demonstrativo de um protocolo já processado pela operadora, classificar como `OMITTED_GUIDE` com $\Delta_{\text{glosa}} = V_{\text{faturado}}$.

   * Se $V_{\text{glosa\_decl}} = 0$, mas $V_{\text{pago}} < Q \times V_{\text{tuss}} - 2$ (tolerância residual de $2$ centavos), classificar como `TUSS_UNDERPAYMENT` com $\Delta_{\text{glosa}} = (Q \times V_{\text{tuss}}) - V_{\text{pago}}$.

2. **Cálculo de Prazo Fatal (SLA de Prescrição de Recurso):**
   Dada a data de emissão do demonstrativo $D_{\text{ret}}$ e o prazo contratual da operadora $P_{\text{operadora}}$ (ex: $30$ ou $60$ dias corridos), a data-limite fatal para protocolo do recurso é:

   $$
   D_{\text{fatal}} = D_{\text{ret}} + P_{\text{operadora}}
   $$

   Os dias restantes na data de referência $D_{\text{hoje}}$ são $d_{\text{rest}} = (D_{\text{fatal}} - D_{\text{hoje}})_{\text{dias}}$. Se $d_{\text{rest}} < 0$, o item recebe flag `EXPIRED_DEADLINE` (não pode entrar em lote automático sem confirmação explícita). Para itens dentro do prazo ($d_{\text{rest}} \ge 0$), o **Score de Prioridade de Ataque** $S_{\text{prio}}$ ordena a fila do faturista combinando valor recuperável e urgência:

   $$
   S_{\text{prio}} = \left\lfloor \frac{\Delta_{\text{glosa}}}{\max(1, d_{\text{rest}})} \right\rfloor
   $$

3. **Algoritmo Oficial do `<ans:hash>` (Epílogo Padrão TISS ANS):**
   Conforme o Componente de Comunicação TISS da ANS, o hash de integridade do arquivo XML é calculado extraindo-se, na ordem exata do documento, os valores de texto (sem espaços de indentação entre tags, apenas o conteúdo interno dos elementos-folha) pertencentes aos blocos `<cabecalho>` e `<prestadorParaOperadora>` (ou `<operadoraParaPrestador>`), concatenando tudo em uma única string $S_{\text{folhas}}$:

   $$
   H_{\text{TISS}} = \text{MD5}\Big(\text{encode}_{\text{ISO-8859-1}}(S_{\text{folhas}})\Big)
   $$

   O resultado hexadecimal de $32$ caracteres minúsculos é inserido em `<ans:epilogo><ans:hash>{H_TISS}</ans:hash></ans:epilogo>`.

### 3.2 Entidades do Banco (`entities.py`)

1. **`HealthInsurer`**: `id`, `ans_code` (string de 6 dígitos única, ex: `"326305"`), `name`, `cnpj`, `appeal_deadline_days` (`int`, default `30`), `created_at`.

2. **`TussPriceRule`**:

   * Chave composta única: `(insurer_id, tuss_code)`.

   * Campos: `tuss_code` (8 dígitos, ex: `"10101012"`, `"40901122"`), `description`, `agreed_unit_cents` (`int`).

3. **`BillingBatch`** (Lote TISS Enviado):

   * `id`, `insurer_id`, `batch_number` (`numeroLote`), `protocol_number` (`numeroProtocolo` opcional), `guide_type` (`"CONSULTA"` | `"SP_SADT"`), `sent_date`, `total_billed_cents`, `guides_count`, `xml_sha256` (evita importação duplicada do mesmo arquivo).

4. **`BilledGuide`**:

   * Chave única composta: `(insurer_id, provider_guide_number)`.

   * Campos: `batch_id`, `provider_guide_number` (`numeroGuiaPrestador`), `insurer_guide_number` (`numeroGuiaOperadora` opcional), `authorization_password` (`senha`), `beneficiary_card` (`numeroCarteira`), `beneficiary_name`, `execution_date`, `total_billed_cents`, `reconciliation_status` (`"PENDING_RETURN"`, `"PAID_FULL"`, `"PARTIAL_OR_DENIED"`, `"OMITTED_IN_RETURN"`).

5. **`BilledItem`**:

   * `id`, `guide_id`, `sequence_number` (`sequencialItem`), `tuss_code`, `procedure_description`, `quantity`, `unit_billed_cents`, `total_billed_cents`.

6. **`GlosaItem`**:

   * Chave única de idempotência: `(guide_id, billed_item_id_nullable, glosa_category, ans_glosa_code)`.

   * Campos: `insurer_id`, `return_protocol`, `statement_date`, `deadline_date`, `glosa_category` (`"EXPLICIT_ANS_CODE"` | `"OMITTED_GUIDE"` | `"TUSS_UNDERPAYMENT"`), `ans_glosa_code` (código Tabela 38 ANS ex: `"1006"`, `"1401"`, `"0000"` para omissa), `ans_glosa_description`, `reversibility_tier` (`"ALTA"` | `"MEDIA"` | `"BAIXA"`), `billed_cents`, `paid_cents`, `glosa_cents` ($\Delta_{\text{glosa}} > 0$), `custom_justification` (texto técnico pronto e editável), `status` (`"OPEN"`, `"IN_APPEAL_BATCH"`, `"RECOVERED"`, `"WRITTEN_OFF"`), `appeal_batch_id` (opcional).

7. **`AppealBatch`** (Lote de Recurso Gerado):

   * `id`, `insurer_id`, `appeal_lot_number` (sequencial numérico), `origin_protocol_number`, `items_count`, `total_appealed_cents`, `tiss_epilogo_hash` (32 chars MD5), `status` (`"GENERATED"`, `"SUBMITTED"`, `"PARTIALLY_PAID"`, `"PAID"`), `created_at`.

## 4. Especificação dos Módulos Core

### Módulo A: `ans_catalog/table38_rules.py`

Mapear em dicionário determinístico pelo menos **18 códigos reais e de alta incidência da Tabela 38 da ANS** (Terminologia de Mensagens — Glosas, Negativas e Outras), contendo descrição oficial, classificacão de reversibilidade (`ALTA`, `MEDIA`, `BAIXA`) e **Template Parametrizado de Justificativa de Recurso** (com placeholders `{numero_guia}`, `{senha_autorizacao}`, `{codigo_tuss}`, `{data_execucao}`, `{valor_cobrado_brl}`, `{valor_contratado_brl}`):

* Exemplos obrigatórios:

  * `1006` (*Atendimento realizado fora da vigência do contrato do beneficiário*) -> Reversibilidade `ALTA` quando há senha pré-autorizada pela própria operadora (`senha` preenchida na guia!).

  * `1205` (*Código do prestador inválido*) -> Administrativa / `ALTA`.

  * `1401` (*Procedimento não autorizado*) -> `ALTA` quando consta número de guia da operadora/senha de autorização válida no XML original.

  * `1702` (*Cobrança de procedimento em duplicidade*) -> `MEDIA` (justificar lateralidade/horários distintos em exames bilaterais ou sessões seriadas).

  * `1801` (*Valor do procedimento superior ao valor contratado*) -> `ALTA` (confrontar diretamente com o valor registrado em `TussPriceRule`).

  * `2004` (*Ausência de assinatura do beneficiário ou profissional*) -> `ALTA` (anexar cópia digitalizada da guia física assinada).

  * `2503` (*Guia apresentada fora do prazo contratual*) -> `MEDIA` (comprovar data do protocolo original de envio `BillingBatch.sent_date`).

  * `9901` (Código interno para *Glosa Silenciosa / Guia Omissa no Demonstrativo*) -> `ALTA` (exigir processamento integral citando número do lote e protocolo de recepção).

### Módulo B: `tiss_ingestor` (`xml_utils.py`, `parser_envio.py`, `parser_retorno.py`)

1. **Leitura Segura Multi-Encoding:** Detectar declaração `<?xml ... encoding="ISO-8859-1"?>` ou BOM UTF-8; decodificar os bytes com segurança e passar para `defusedxml.ElementTree.fromstring`.

2. **Extração Independente de Namespace:** Criar helper `local_tag(elem)` que remove `{uri}` de `elem.tag`, permitindo navegar com precisão em qualquer versão da família TISS (`3.05.00`, `4.00.00`, `4.01.00`).

3. **Suporte a `loteGuias`:** Ler cabeçalho (`registroANS`, `sequencialTransacao`, `dataRegistroTransacao`), iterar sobre `guiaConsulta` e `guiaSP-SADT` (extraindo `procedimentosExecutados` -> `procedimentoExecutado`, quantidades e valores).

4. **Suporte a `demonstrativoAnaliseConta`:** Extrair número do demonstrativo/protocolo, data de emissão, guias analisadas, valores informados vs. liberados vs. glosados por item e tags `motivosGlosa` -> `codigoGlosa`.

### Módulo C: `tiss_appeal_builder` (`xml_exporter.py`, `epilogo_hash.py`, `pdf_exporter.py`)

1. **Gerador XML TISS v4.01.00 (`guiaRecursoGlosa`):**

   * Agrupar itens selecionados de uma mesma operadora e protocolo de origem em uma estrutura XML canônica `ans:mensagemTISS` (`xmlns:ans="http://www.ans.gov.br/padroes/tiss/schemas"`):

     * `<ans:cabecalho>`: `<ans:identificacaoTransacao>` (`tipoTransacao` = `RECURSO_GLOSA`, sequencial, data e hora), `<ans:origem>` (CNPJ/código prestador), `<ans:destino>` (`registroANS` da operadora), `<ans:Padrao>4.01.00</ans:Padrao>`.

     * `<ans:prestadorParaOperadora><ans:recursoGlosa><ans:guiaRecursoGlosa>`: dados do contrato, número do lote de recurso, protocolo do demonstrativo contestado e lista `<ans:opcaoRecurso><ans:recursoGuia>` / `<ans:itensGuia>` contendo data, número da guia, código TUSS, código da glosa contestada (`codGlosaItem`), `valorRecursado` formatado com 2 casas decimais (`123.45` derivado de `cents / 100` via `Decimal`) e `justificativaItem`.

     * `<ans:epilogo><ans:hash>`: calculado via `compute_tiss_epilogo_hash(root)`.

2. **Gerador PDF Espelho de Recurso (`fpdf2`):**

   * Documento formal pronto para impressão/anexo no portal da operadora: cabeçalho institucional da clínica (Nome, CNES, CNPJ), dados da operadora (Nome + Registro ANS), resumo financeiro do lote recursado, tabela analítica guia a guia com as justificativas completas sem truncamento, hash MD5 do arquivo XML correspondente e campo de assinatura do Auditor/Faturista Responsável.

## 5. Contratos de API REST (FastAPI)

* `GET /api/health` -> `{"status": "ok"}`

* `POST /api/demo/seed` -> Roda `generate_tiss_fixtures.py` se `sample_tiss/` não existir, cadastra 2 Operadoras reais de exemplo (*Operadora Saúde Vida ANS 326305* com prazo 30d e *Convênio MedPlus ANS 359017* com prazo 45d), popula Tabela TUSS e processa os XMLs de exemplo gerando glosas abertas com diferentes prazos de vencimento. Executar automaticamente no startup se o banco estiver vazio!

* `GET /api/insurers`, `POST /api/insurers`, `GET /api/insurers/{id}/tuss`, `POST /api/insurers/{id}/tuss/import` -> Gestão de operadoras e importação CSV da tabela TUSS negociada.

* `POST /api/tiss/upload-billing` -> Upload de XML `loteGuias` (envio). Idempotente por `xml_sha256` e `(insurer_id, provider_guide_number)`.

* `POST /api/tiss/upload-return` -> Upload de XML `demonstrativoAnaliseConta` (retorno). Dispara `glosa_auditor/reconciler.py` cruzando com as guias enviadas e tabela TUSS, retornando resumo imediato (`total_glosa_cents`, `explicit_count`, `omitted_guides_count`, `tuss_underpayment_count`).

* `GET /api/tiss/samples` & `GET /api/tiss/samples/{filename}` -> Lista e baixa os XMLs de `sample_tiss/` para teste em 1 clique no frontend.

* `GET /api/dashboard` -> KPIs executivos: Total Faturado Auditado, Total Glosado Aberto (R\$), **Valor Crítico Vencendo em** $\le 7$ **Dias (R\$)**, Taxa de Glosa Global (%), Top Motivos Tabela 38 ANS e Comparativo por Operadora.

* `GET /api/glosas` & `PATCH /api/glosas/{id}` -> Lista filtrável por operadora, categoria, reversibilidade e urgência SLA (ordenada por $S_{\text{prio}}$ decrescente por padrão) + atualização da `custom_justification` ou baixa manual.

* `POST /api/appeals` -> Recebe `{ "insurer_id": int, "glosa_ids": [int, ...] }`, valida que todos pertencem à mesma operadora e estão `OPEN`, gera o `AppealBatch`, calcula o `<ans:hash>` e atualiza os itens para `IN_APPEAL_BATCH`.

* `GET /api/appeals`, `PATCH /api/appeals/{id}/status` -> Lista lotes de recurso e permite marcar valores efetivamente recuperados (`RECOVERED`).

* `GET /api/appeals/{id}/xml` -> Download `application/xml` (`ISO-8859-1`) do arquivo oficial `loteRecursoGlosa_{lot}.xml`.

* `GET /api/appeals/{id}/pdf` -> Download `application/pdf` do Espelho Técnico de Recurso.

## 6. Experiência de Usuário (Frontend Next.js)

Design System Híbrido **Sens Labs** (estritamente preservado nas refatorações): **Portão de Entrada (`AuthLayout.tsx`, `/login` e modais dark em `AuthPaywallContext.tsx`)** em Dark Mode metálico (`obsidian`/`graphite`, `blueprint-grid`, hairline e corner brackets) e **Chão de Fábrica (`DashboardLayout.tsx` + painéis B2B)** em Light Mode de alta densidade (`bg-slate-50`, superfícies `bg-zinc-100`, cards `bg-white border-slate-200`, ações principais em `bg-obsidian text-ice`, geometria seca `rounded-md`/`rounded-sm` sem `rounded-xl`/`rounded-2xl`/`rounded-full`, verde esmeralda/âmbar/vermelho dessaturados para status/SLA e tipografia `Space Grotesk` + `Inter` + `JetBrains Mono tabular-nums` em todos os valores R\$, códigos TUSS, números de guia e hashes TISS).

1. **Dashboard de Receita & Glosas (`/`):**

   * 4 KPI Cards de impacto imediato: **Total Recuperável em Aberto (R\$)**, **Urgente: Prescreve em** $\le 7$ **Dias (R\$)** (destaque de urgência), **Guias Omissas Detectadas (Glosa Silenciosa)** e **Índice Geral de Glosa (%)**.

   * Painel comparativo de vazamento por Operadora (`InsurerLeakageChart`) + Top 5 Códigos Tabela 38 ANS que mais drenam o caixa da clínica.

2. **Central de Conciliação XML TISS (`/upload`):**

   * Fluxo guiado em 2 passos claros: **Passo 1: XML de Envio (`loteGuias`)** e **Passo 2: XML Demonstrativo da Operadora (`demonstrativoAnaliseConta`)**, com inspeção instantânea no navegador (`TissXmlDropzone` lê as primeiras tags do arquivo antes do envio para avisar se o usuário trocou o arquivo de envio pelo de retorno!).

   * Botão **"Simular Conciliação com XMLs Reais de Exemplo"** para demonstrar um lote inteiro sendo auditado ao vivo em 2 segundos.

3. **Mesa de Recursos Priorizada (`/glosas`):**

   * Tabela de alta densidade operacional ordenada pelo Score de Prioridade Financeira/SLA ($S_{\text{prio}}$), exibindo: Badge de Contagem Regressiva (`SlaCountdownBadge`), Operadora, Guia/Senha, Código TUSS, Categoria/Código ANS, Chance de Reversão (`ALTA`), Valor Glosado (R\$) e botão **"Revisar Justificativa"**.

   * Checkbox de seleção múltipla por operadora com barra flutuante inferior: *"X glosas selecionadas • Total do Recurso: R\$ XX.XXX,XX -> Gerar Lote Oficial TISS (XML + PDF)"*.

4. **Lotes de Recurso & Protocolos (`/appeals`) e Convênios/TUSS (`/insurers`):**

   * Em `/appeals`: histórico de lotes gerados exibindo o `<ans:hash>` MD5 oficial, botões diretos **"Baixar XML TISS v4.01"** e **"Baixar Dossiê PDF"**, mais ação para registrar deferimento/pagamento pela operadora.

   * Em `/insurers`: gestão de prazos de recurso por convênio e tabela de preços TUSS acordados.

## 7. Sequência de Execução Passo a Passo (Checklist do Agente)

Execute rigorosamente nesta ordem sem pular etapas:

### Fase 1: Bootstrap, Fixtures XML TISS Realistas & Hash Epílogo ANS

* \[ \] Criar estrutura de diretórios do monorepo (`backend/`, `frontend/`, `scripts/`, `sample_tiss/`).

* \[ \] Configurar `backend/pyproject.toml` (ou `requirements.txt` + `.venv`) com `fastapi`, `uvicorn`, `sqlmodel`, `defusedxml`, `fpdf2`, `python-multipart`, `pytest`, `httpx`.

* \[ \] Implementar `app/modules/tiss_appeal_builder/epilogo_hash.py` e validar matematicamente a extração de nós-folha e o hash `MD5` em `ISO-8859-1`.

* \[ \] Escrever e executar `scripts/generate_tiss_fixtures.py` gerando em `sample_tiss/`:

  1. `tabela_tuss_acordada.csv` (15 procedimentos médicos/exames reais como Consulta `10101012`, Ressonância `41101014`, Ecocardiograma `40901106`, Sessão Terapia `50000470` com preços em R\$).

  2. `lote_envio_spsadt_outubro.xml` (codificado em `ISO-8859-1` com prefixo `ans:`, contendo 25 guias SP/SADT com senhas de autorização e `<ans:hash>` válido).

  3. `demonstrativo_retorno_outubro.xml` (contendo pagamento integral de 13 guias, **6 guias com glosas explícitas da Tabela 38 ANS** como `1401`, `1801` e `1006` mesmo tendo senha autorizada, **3 guias com pagamento abaixo da tabela TUSS sem código de glosa**, e **3 guias inteiras omitidas silenciosamente**!).

  4. `lote_envio_consultas_novembro.xml` e `demonstrativo_retorno_novembro.xml` (em `UTF-8` para validar segunda operadora e prazos críticos de SLA próximos do vencimento).

### Fase 2: Parsers Seguros, Conciliador Determinístico, Exportadores & Testes Pytest

* \[ \] Implementar `app/models/entities.py`, `app/db.py`, `ans_catalog/table38_rules.py`, `tiss_ingestor/`, `glosa_auditor/reconciler.py` e `tiss_appeal_builder/` (`xml_exporter.py` + `pdf_exporter.py`).

* \[ \] Implementar `app/seed.py` e todas as rotas FastAPI (`routes_insurers`, `routes_tiss_upload`, `routes_glosas`, `routes_appeals`).

* \[ \] Escrever suíte completa em `backend/tests/`:

  1. `test_epilogo_hash.py`: comprova que o cálculo de `<ans:hash>` ignora quebras de linha/indentação entre tags e muda imediatamente se $1$ centavo do XML for adulterado; testa também bloqueio de payload malicioso XXE pelo `defusedxml`.

  2. `test_tiss_parsers.py`: valida leitura perfeita tanto de XML em `ISO-8859-1` quanto `UTF-8`, com ou sem prefixo `ans:`.

  3. `test_glosa_reconciler.py`: valida centavo a centavo a detecção simultânea de Glosas Explícitas Tabela 38, Guias Silenciosas/Omissas e Pagamento Menor TUSS, além de garantir idempotência se o mesmo XML for enviado duas vezes.

  4. `test_e2e_appeal_flow.py`: sobe envio + retorno -> lista glosas -> edita justificativa -> gera `AppealBatch` -> baixa `/api/appeals/{id}/xml` (re-parseia o XML gerado validando que é bem-formado, possui `RECURSO_GLOSA` e que o `<ans:hash>` bate com o recalculado!) e baixa `/api/appeals/{id}/pdf` validando header `%PDF-`.

* \[ \] Executar `pytest -v` e garantir **100% de aprovação**.

### Fase 3: Frontend Next.js Completo

* \[ \] Inicializar `frontend/` com Next.js 14+ App Router, TypeScript estrito, Tailwind CSS e `lucide-react`.

* \[ \] Implementar `src/lib/money.ts` e `src/lib/api.ts` (`NEXT_PUBLIC_API_URL=http://localhost:8000`).

* \[ \] Construir todas as telas (`/`, `/upload`, `/glosas`, `/appeals`, `/insurers`) e componentes (`TissXmlDropzone`, `SlaCountdownBadge`, `AppealJustificationModal`, `InsurerLeakageChart`).

* \[ \] Rodar `npm run build` (e `tsc --noEmit`) garantindo **zero erros de compilação ou tipagem**.

### Fase 4: Orquestração Local & Smoke Test Ponta a Ponta

* \[ \] Criar `Makefile` e `docker-compose.yml` na raiz para subir backend (`:8000`) e frontend (`:3000`) com um único comando.

* \[ \] Subir o backend em background e executar chamadas HTTP reais validando `/api/health`, `/api/dashboard`, `/api/glosas`, criação de lote em `/api/appeals` e integridade binária dos downloads `/xml` e `/pdf`.

* \[ \] Gerar `README.md` claro documentando os 2 comandos para subir o sistema, os números exatos em Reais auditados nos arquivos de exemplo e o funcionamento da validação TISS/ANS.

## 8. Critérios de Aceite Final (Definition of Done)

O trabalho só estará concluído quando TODOS os itens abaixo forem verdadeiros:

1. `pytest` passa 100% dos testes unitários, de segurança XXE, de hash TISS e E2E no `backend/`.

2. `npm run build` compila sem erros de TypeScript ou lint no `frontend/`.

3. Nenhum valor monetário utiliza `float` para armazenamento ou soma de procedimentos/glosas.

4. O motor detecta com precisão os 3 tipos de vazamento financeiro médico: glosa explícita (Tabela 38 ANS), guia omitida silenciosamente no retorno e subpagamento da tabela TUSS contratada.

5. O arquivo `loteRecursoGlosa.xml` exportado é XML TISS v4.01.00 bem-formado, codificado corretamente, com justificativas técnicas parametrizadas e tag `<ans:epilogo><ans:hash>` matematicamente íntegra, acompanhado do Espelho PDF correspondente.

6. O frontend preserva integralmente o **Design System Híbrido Sens Labs** (`AuthLayout.tsx` Dark Mode + `DashboardLayout.tsx` Light Mode, `tailwind.config.js` com tokens Sens Labs, geometria seca `rounded-md`/`rounded-sm`, tipografia `Space Grotesk` + `Inter` + `JetBrains Mono` e badges dessaturados, com zero `rounded-xl`, `rounded-2xl`, `rounded-full` ou regressão para estética Tailwind genérica).