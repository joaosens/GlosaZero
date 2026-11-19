# GlosaZero — Auditoria Determinística TISS & Gerador Oficial de Recursos ANS

Motor determinístico de auditoria de faturamento médico no padrão **TISS v4.01.00 (ANS)**, detecção de glosas explícitas (Tabela 38 ANS), subpagamentos silenciosos abaixo da tabela TUSS e guias inteiras omitidas no demonstrativo de retorno, com geração automática de **`loteRecursoGlosa.xml`** (com cálculo oficial do `<ans:hash>` MD5) e **Dossiê Espelho em PDF**.

---

## Como Subir o Sistema (2 Comandos)

Pré-requisitos locais: **Python 3.11+** (`uv` ou `pip`) e **Node.js 20+**.

### Opção A — Execução Local Direta (Offline-Ready via SQLite)

Após instalar as dependências (`make install` ou setup do `.venv` + `npm install`):

1. **Terminal 1 — Backend FastAPI (`http://localhost:8000`):**
   ```powershell
   cd backend
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
   *(No primeiro boot, o banco SQLite `glosazero.db` é criado e populado automaticamente com 2 operadoras, tabela TUSS contratada e os 2 pares de XMLs de exemplo de `sample_tiss/`.)*

2. **Terminal 2 — Frontend Next.js (`http://localhost:3000`):**
   ```powershell
   cd frontend
   npm run dev
   ```

### Opção B — Docker Compose

```bash
docker compose up --build
```

---

## Números Exatos Auditados nos Fixtures Reais (`sample_tiss/`)

Os arquivos de exemplo em [`sample_tiss/`](./sample_tiss/) são gerados deterministicamente por [`scripts/generate_tiss_fixtures.py`](./scripts/generate_tiss_fixtures.py) e cobrem dois encodings e estilos de namespace TISS distintos:

| Lote / Operadora | Registro ANS | SLA | Encoding / Namespace | Guias Enviadas | Faturado (R$) | Pago (R$) | Glosa Auditada (R$) | Detalhamento das Perdas |
| :--- | :---: | :---: | :--- | :---: | ---: | ---: | ---: | :--- |
| **Lote Outubro SP/SADT** (*Operadora Saúde Vida*) | `326305` | `30d` | `ISO-8859-1` / prefixo `ans:` | `25` | `R$ 11.149,50` | `R$ 5.849,50` | **`R$ 5.300,00`** | `13` pagas integrais • `6` glosas explícitas ANS (`R$ 2.990,00`) • `3` subpagamentos TUSS (`R$ 320,00`) • `3` guias omissas (`R$ 1.990,00`) — **vencendo em 4 dias** |
| **Lote Novembro Consultas** (*Convênio MedPlus*) | `359017` | `45d` | `UTF-8` / default namespace | `12` | `R$ 2.160,00` | `R$ 1.350,00` | **`R$ 810,00`** | `6` pagas integrais • `3` glosas explícitas ANS (`R$ 540,00`) • `2` subpagamentos TUSS (`R$ 90,00`) • `1` guia omissa (`R$ 180,00`) — **vencendo em 33 dias** |
| **Consolidado Global** | — | — | — | **`37`** | **`R$ 13.309,50`** | **`R$ 7.199,50`** | **`R$ 6.110,00`** | **`18` itens abertos** (`45,90%` sobre faturado) • Urgente `<= 7 dias`: **`R$ 5.300,00`** • Guias Omissas: **`4` guias (`R$ 2.170,00`)** |

---

## Garantias de Engenharia & Conformidade TISS/ANS

1. **Zero Ponto Flutuante para Dinheiro:**
   - Todos os valores monetários trafegam e são persistidos exclusivamente como inteiros em **centavos** (`int` / `BIGINT`), com conversão de XML/CSV via `Decimal` (`ROUND_HALF_UP`) no backend e formatação inteira no frontend (`src/lib/money.ts`). Taxas são calculadas em **basis points inteiros (`bps`)**.
2. **Segurança XML Estrita (Anti-XXE):**
   - Toda leitura XML de entrada usa `defusedxml.ElementTree.fromstring` com `forbid_dtd=True`, `forbid_entities=True` e `forbid_external=True`, bloqueando ataques XXE e *Billion Laughs*.
3. **Resiliência Multi-Encoding & Namespaces:**
   - O parser detecta automaticamente `ISO-8859-1`, `UTF-8` (com/sem BOM) e `windows-1252` pelo prólogo XML, normalizando nomes locais de tags (`local_tag`) independentemente de prefixos (`ans:`, `tiss:` ou namespace default).
4. **Cálculo Oficial do `<ans:epilogo><ans:hash>`:**
   - Implementado em [`backend/app/modules/tiss_appeal_builder/epilogo_hash.py`](./backend/app/modules/tiss_appeal_builder/epilogo_hash.py): extrai, em ordem exata de documento, apenas o conteúdo textual dos elementos-folha dentro de `<cabecalho>` e `<prestadorParaOperadora>` / `<operadoraParaPrestador>` (ignorando espaços/quebras de indentação entre tags pai), codifica em `ISO-8859-1` e calcula o hash `MD5` hexadecimal minúsculo de 32 caracteres inserido em `<ans:epilogo><ans:hash>`.
5. **Priorização de Fila por SLA & Valor ($S_{\text{prio}}$):**
   - Prazo fatal $D_{\text{fatal}} = D_{\text{ret}} + P_{\text{operadora}}$. Itens vencidos recebem flag `EXPIRED_DEADLINE` e não entram em lote sem confirmação explícita (`allow_expired=true`). Itens vigentes são ordenados por $S_{\text{prio}} = \lfloor \Delta_{\text{glosa}} / \max(1, d_{\text{rest}}) \rfloor$.
6. **Dossiê PDF Espelho (`fpdf2`):**
   - Geração pura em memória sem dependências C nativas externas, contendo resumo da operadora, protocolo contestado, detalhamento analítico guia a guia com justificativa Tabela 38 ANS integral, hash MD5 do XML correspondente e assinatura do auditor responsável.

---

## Comandos de Validação

### Backend (`pytest`)
```powershell
backend\.venv\Scripts\pytest.exe backend\tests -v
```
Cobre:
- `test_epilogo_hash.py`: invariância a indentação/espaços, sensibilidade a `R$ 0,01` e bloqueio XXE / Billion Laughs.
- `test_tiss_parsers.py`: parsing `ISO-8859-1` (`ans:`) e `UTF-8` (sem prefixo), validação de `<ans:hash>` e rejeição de envio/retorno trocados.
- `test_glosa_reconciler.py`: conciliação centavo a centavo das 3 categorias de perda financeira, SLA e idempotência de reprocessamento.
- `test_e2e_appeal_flow.py`: fluxo REST completo (`/api/insurers`, `/api/tiss/*`, `/api/dashboard`, `/api/glosas`, `/api/appeals`, downloads `/xml` e `/pdf` e baixa `PAID`).

### Frontend (`TypeScript` & `Next.js Build`)
```powershell
cd frontend
npx tsc --noEmit
npm run build
```
