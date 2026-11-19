# NIGHT_SHIFT_AUDIT — GlosaZero

**Data da Auditoria:** 2026-11-18  
**Escopo:** Code Review de `epilogo_hash.py`, Parsers TISS & Reconciliador, Compatibilidade Retroativa TISS `3.05.00` + `4.01.00`, Painel **Ranking de Glosas por Operadora**, **Minuta Formal de Notificação de Cobrança ANS** no PDF e Camada SaaS Multi-Tenant + Paywall (`HTTP 402`).

---

## 1. Code Review & Correções Determinísticas
1. **`backend/app/modules/tiss_appeal_builder/epilogo_hash.py`:**
   - `_collect_leaf_texts` passou a validar `elem.text.strip()`, ignorando textos compostos apenas por indentação/espaços em tags-folha vazias antes da concatenação e cálculo MD5 em `ISO-8859-1`.
2. **`backend/app/modules/tiss_ingestor/parser_retorno.py`:**
   - Corrigida dupla iteração em XMLs TISS `4.01.00` onde `<dadosConta>` encapsula `<dadosProtocolo>`: o parser busca primeiro `<dadosProtocolo>` e somente utiliza `<dadosConta>` como nó de protocolo quando `<dadosProtocolo>` está ausente (padrão TISS `3.05.00`).
3. **`backend/app/modules/glosa_auditor/reconciler.py`:**
   - Corrigido risco de colisão em guias com múltiplos procedimentos repetidos na mesma guia: `_match_billed_item` agora rastreia `used_item_ids: set[int]` impedindo que duas ocorrências de retorno apontem para o mesmo `BilledItem`.
   - Concatenação de múltiplos motivos de glosa (`ret_item.reasons[1:]`) preservada na justificativa técnica automática para que códigos secundários não sejam descartados silenciosamente.
4. **Invariante AST Zero-`float` / Zero-`pass`:** Validado por `tests/test_tiss_305_ranking_notice_and_saas.py::test_zero_float_and_zero_pass_ast` em `backend/app/**/*.py` e `scripts/generate_tiss_fixtures.py` (`0` usos de `float()` e `0` instruções `pass`). Fatores `<reducaoAcrescimo>` utilizam `Decimal` + `ROUND_HALF_UP` via `apply_reduction_factor_cents`.

---

## 2. Expansões TISS & FinOps Implementadas

### 2.1 Compatibilidade Retroativa TISS `3.05.00` & `4.01.00`
- **Detecção & Parsers (`backend/app/modules/tiss_ingestor/`):**
  - `detect_tiss_version` lê `<Padrao>` (`4.01.00`) e `<versaoPadrao>` (`3.05.00`).
  - `parser_envio.py` aceita `<procedimentoExecutado>` (`4.01.00`) e `<procedimentoRealizado>` (`3.05.00`), `<quantidadeExecutada>` / `<qtdExecutada>`, `<valorUnitario>` / `<valorProcedimento>`, `<dataExecucao>` e `<reducaoAcrescimo>`.
  - `parser_retorno.py` aceita `<dadosProtocolo>` / `<dadosConta>`, `<dadosGuia>` / `<guiaAnalisada>`, `<detalhesGuia>` / `<detalhesConta>`, `<valorLiberado>` / `<valorProcessado>`, `<valorGlosa>` / `<valorGlosaItem>` e `<motivoGlosa>` / `<tipoGlosa>`.
- **Exportação XML (`backend/app/modules/tiss_appeal_builder/xml_exporter.py` & `routes_appeals.py`):**
  - `GET /api/appeals/{id}/xml?tiss_version=4.01.00|3.05.00` emite `<ans:versaoPadrao>3.05.00</ans:versaoPadrao>` ou `<ans:Padrao>4.01.00</ans:Padrao>` sempre recalculando o hash `<ans:epilogo><ans:hash>` oficial.

### 2.2 Ranking de Glosas por Operadora & Minuta Formal ANS
- **Ranking (`routes_glosas.py` + `frontend/src/components/InsurerGlosaRankingPanel.tsx`):**
  - Novos endpoints/campos `GET /api/insurers/ranking` e `DashboardResponse.insurer_ranking` (`InsurerGlosaRankingItem`): `% de Perda` (`loss_rate_bps`), `Valor Retido` (`retained_cents`), `Faturado Auditado` (`total_billed_cents`), `Tempo Médio Análise` em dias (`avg_processing_days`) e `Guias Omissas`. Exibido em `/` e `/insurers`.
- **Minuta Formal ANS (`pdf_exporter.py`):**
  - Adicionada página/documento formal `"MINUTA FORMAL DE NOTIFICACAO EXTRAJUDICIAL DE COBRANCA E RECURSO DE GLOSA (ANS)"`, incluída no pacote completo (`?mode=full`) e disponível isoladamente via `GET /api/appeals/{id}/pdf?mode=ans_notice` com botões diretos em `/glosas` e `/appeals`.

### 2.3 Camada SaaS Multi-Tenant & Paywall (`HTTP 402`)
- **Isolamento (`tenant_id`):** Presente em `HealthInsurer` (`uq_insurer_tenant_ans` em `(tenant_id, ans_code)`), `TussPriceRule`, `BillingBatch`, `BilledGuide`, `GlosaItem` e `AppealBatch`. Sem token JWT, usa o tenant local `"default"` (`PRO`) mantendo compatibilidade integral com fluxos locais.
- **Auth & Demo:** `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` e **Acesso Rápido Demo** (`POST /api/auth/demo-login`, provisionando tenant `FREE` populado).
- **Paywall Server-Side & Webhooks:** `GET /api/appeals/{id}/xml` e `GET /api/appeals/{id}/pdf` aplicam `Depends(require_pro_plan)` -> `HTTP 402` (`PAYWALL_FREE_TIER_LIMIT`, valor `49700` centavos = R$ 497,00) para contas `FREE`, desbloqueado via webhooks HMAC-SHA256 `/api/billing/webhooks/pix` e `/api/billing/webhooks/stripe`.

---

## 3. Verificação Final & Base Local
- **SQLite Populado (`backend/glosazero.db`):** `2` operadoras, `30` regras TUSS, `18` glosas abertas somando `611000` centavos (`R$ 6.110,00`).
- **Backend (`pytest -v`):** **`12 passed, 0 failed`** (`GlosaZero/backend/.venv/Scripts/python.exe -m pytest -v`) cobrindo MD5 epílogo, XXE/Billion Laughs, parsers ISO-8859-1/UTF-8, reconciliador idempotente, SLA/Prioridade, TISS `3.05.00`, Ranking, Minuta ANS PDF, AST zero-`float`/zero-`pass` e SaaS `402` + Pix/Stripe.
- **Frontend (`npx tsc --noEmit && npm run build`):** Exit code **`0`**, build Next.js 14.2.35 concluído com **`8/8` páginas estáticas** (`/`, `/_not-found`, `/appeals`, `/glosas`, `/insurers`, `/upload`).
