# GlosaZero — Auditoria Determinística TISS & Recuperação Oficial de Glosas ANS

> **Sens Labs // HLT-02** — Plataforma B2B de Prevenção de Glosas Médicas, Conciliação XML TISS (`v3.05.00` e `v4.01.00`) e Geração de Recursos Oficiais ANS.

---

## 🎯 Resumo do Escopo

O **GlosaZero** audita em segundos os lotes XML TISS enviados e os demonstrativos de retorno das operadoras para detectar **100% das glosas explícitas (Tabela 38 ANS), guias omissas silenciosas e subpagamentos abaixo da tabela TUSS contratada** com precisão matemática em centavos inteiros. Ao final da conciliação, o sistema gera automaticamente o arquivo oficial **`loteRecursoGlosa.xml`** (com cálculo normativo do `<ans:hash>` MD5) e o **Dossiê Técnico + Minuta de Notificação ANS em PDF** prontos para protocolo.

---

## 👤 Perfil do Usuário

* **Para quem é:** Donos de clínicas médicas, laboratórios de diagnóstico por imagem, clínicas de oncologia/terapia ABA, hospitais-dia e coordenadores de faturamento hospitalar que faturam entre **R$ 100 mil e R$ 800 mil/mês** via convênios TISS.
* **Qual dor resolve:**
  * **Perda invisível de 5% a 12% do faturamento líquido:** Operadoras aplicam glosas administrativas (ex: códigos `1006`, `1401`, `1801`), pagam valores unitários menores que a tabela TUSS negociada sem avisar ou simplesmente "somem" com guias inteiras no demonstrativo (*glosa silenciosa*).
  * **Perda de prazos fatais (SLA de 30 a 60 dias):** Cruzar arquivos XML de `ISO-8859-1` e `UTF-8` em planilhas manuais faz com que o prazo contratual de contestação prescreva antes que o faturista consiga montar o recurso.
  * **Rejeição técnica no portal do convênio:** Montar na mão o XML de `guiaRecursoGlosa` respeitando namespaces ANS e o hash MD5 do `<ans:epilogo>` costuma gerar erros de validação no portal da operadora.

---

## 🚀 Passo a Passo de Uso

### 1. Acesso Imediato ou Simulação em 1 Clique (`/login`, `/register` ou `/`)
* Na página inicial (`/`), você pode clicar em **"Simular Auditoria em 1 Clique"** no **Simulador de Auditoria TISS** para ver na hora como o motor barra guias críticas antes do envio ao convênio (economizando **R$ 14.820,00** no lote modelo de 42 guias).
* Para operar no painel completo, acesse `/login` e clique em **"Testar com Conta Demo Gratuita em 1 Clique"** ou crie o workspace isolado da sua clínica em `/register`.

### 2. Cadastro de Convênios & Tabela TUSS Acordada (`/insurers`)
* Cadastre suas operadoras com o **Registro ANS de 6 dígitos** (ex: `326305`, `359017`) e o **Prazo Contratual de Recurso em dias** (`30`, `45`, `60` dias).
* Importe o arquivo `.csv` da sua **Tabela TUSS Contratada** (ou adicione códigos manualmente) para que o motor detecte cortes tarifários silenciosos mesmo quando a operadora não informa código de glosa.

### 3. Conciliação XML TISS Envio vs. Retorno (`/upload`)
* Faça upload do **Passo 1: XML de Envio (`loteGuias`)** e do **Passo 2: XML Demonstrativo da Operadora (`demonstrativoAnaliseConta`)**.
* O dropzone valida a assinatura `<mensagemTISS>` direto no navegador e bloqueia arquivos invertidos antes mesmo do envio.
* *Dica para avaliação rápida:* Use os botões **"Simular Outubro SP/SADT (25 Guias • R$ 5.300,00)"** ou **"Simular Novembro Consultas (12 Guias • UTF-8)"** no topo da tela `/upload` para rodar a conciliação ao vivo com os XMLs reais da pasta [`sample_tiss/`](./sample_tiss/).

### 4. Priorização por SLA & Revisão de Justificativa (`/glosas`)
* A **Mesa de Recursos** ordena automaticamente todas as perdas encontradas pelo **Score de Prioridade Financeira** ($S_{\text{prio}} = \lfloor \Delta_{\text{glosa}} / \max(1, d_{\text{rest}}) \rfloor$), destacando em vermelho itens que vencem em $\le 5$ dias (`SlaCountdownBadge`).
* Clique em **"Revisar Justificativa"** em qualquer item para ajustar a argumentação técnica pré-preenchida com base na **Tabela 38 da ANS** (citando número da guia, senha pré-autorizada, código TUSS e valor contratado).
* Selecione as glosas de uma mesma operadora e clique em **"Gerar Lote Oficial TISS (XML + PDF)"**.

### 5. Download do XML Oficial TISS & Dossiê PDF (`/appeals`)
* Em **Lotes & Protocolos**, copie o `<ans:hash>` MD5 oficial e baixe os 4 entregáveis do lote:
  * **XML TISS `v4.01.00`** (`loteRecursoGlosa_{lote}.xml` em `ISO-8859-1`)
  * **XML TISS `v3.05.00`** (para operadoras com portal legado)
  * **Dossiê Técnico Completo (`.PDF`)** com espelho analítico guia a guia
  * **Minuta Formal de Notificação ANS (`.PDF`)** para cobrança extrajudicial
* Após protocolar no portal da operadora e receber o crédito, clique em **"Marcar Protocolado"** ou **"Registrar Deferimento / Pago"** para atualizar o KPI de **Já Recuperado (R$)** no painel executivo.

---

## 💳 Fluxo de Pagamento

O **GlosaZero** opera no modelo **Free-to-Audit / Pay-to-Export** para que qualquer clínica possa comprovar o dinheiro recuperável antes de assinar:

* **Avaliação Gratuita (Plano FREE):**
  * Acesso ao simulador pré-envio, cadastro de operadoras/TUSS, upload e conciliação ilimitada de XMLs TISS, visualização do Dashboard Executivo e revisão de justificativas na Mesa de Recursos.
* **Assinatura GlosaZero PRO Clínicas — `R$ 497,00 / mês`:**
  * Desbloqueia a exportação irrestrita dos arquivos oficiais de entrega (`loteRecursoGlosa.xml` v3.05/v4.01 com `<ans:hash>` MD5, Espelho Técnico PDF e Minuta Formal ANS).
  * Quando o usuário no plano `FREE` clica para baixar qualquer XML ou PDF oficial (ou clica em **"Assinar PRO • R$ 497/mês"** na barra superior), o backend retorna `HTTP 402` e abre o **Checkout Mercado Pago** com duas opções imediatas:
    1. **Pix Transparente (Mercado Pago):** Exibe QR Code e código **Pix Copia e Cola** com liberação instantânea via webhook (`POST /api/billing/webhooks/mercadopago` / `/pix`) assim que o pagamento é confirmado.
    2. **Mercado Pago Checkout Pro (Cartão / Boleto):** Redireciona para o link seguro do **Mercado Pago Checkout Pro** (`pref_id` exclusivo do workspace) permitindo parcelamento em até 12x no cartão corporativo com ativação automática pós-confirmação.

---

## 💡 Dicas de Otimização

1. **Mantenha a Tabela TUSS sempre atualizada por convênio:** Muitas operadoras reduzem o valor unitário de exames (ex: pagar R$ 300,00 em vez de R$ 380,00 no código `40901106`) sem informar código de glosa no XML. Sem a Tabela TUSS cadastrada em `/insurers`, essa perda passa despercebida.
2. **Ataque primeiro os itens com SLA Crítico (`<= 5 dias`):** Use o filtro **Urgência SLA -> Crítico** na Mesa de Recursos toda segunda-feira para garantir que nenhum lote prescreva por perda de prazo contratual.
3. **Preserve a Senha de Autorização no XML de Envio:** Quando uma operadora glosa com código `1006` (*fora da vigência*) ou `1401` (*não autorizado*) mesmo havendo `senha` válida na guia, a chance de reversão na Tabela 38 ANS é **ALTA** — o GlosaZero já inclui automaticamente a senha e a guia da operadora na justificativa.
4. **Use a versão TISS correta do portal da operadora:** Se o portal de upload do convênio exigir padrão anterior, baixe diretamente o arquivo **XML `v3.05`** em `/appeals` com o `<ans:hash>` recalculado para a respectiva versão.
5. **Documente o protocolo com a Minuta Formal ANS:** Para guias omissas (*glosa silenciosa*) que não aparecem no demonstrativo de retorno, anexe a **Minuta Formal ANS (`.PDF`)** junto ao protocolo de envio original para acelerar a regularização em junta administrativa.

---

## Anexo Técnico — Inicialização Local & Fixtures Auditados

### Como Subir em Desenvolvimento (SQLite Local)

1. **Backend FastAPI (`http://localhost:8000`):**
   ```powershell
   cd backend
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Frontend Next.js (`http://localhost:3000`):**
   ```powershell
   cd frontend
   npm run dev
   ```

### Números Exatos Auditados em `sample_tiss/`

| Lote / Operadora | Registro ANS | SLA | Encoding / Namespace | Guias | Faturado (R$) | Pago (R$) | Glosa Auditada (R$) | Detalhamento |
| :--- | :---: | :---: | :--- | :---: | ---: | ---: | ---: | :--- |
| **Lote Outubro SP/SADT** (*Operadora Saúde Vida*) | `326305` | `30d` | `ISO-8859-1` / `ans:` | `25` | `R$ 11.149,50` | `R$ 5.849,50` | **`R$ 5.300,00`** | `13` pagas • `6` glosas ANS (`R$ 2.990,00`) • `3` subpagtos TUSS (`R$ 320,00`) • `3` omissas (`R$ 1.990,00`) — **vencendo em 4 dias** |
| **Lote Novembro Consultas** (*Convênio MedPlus*) | `359017` | `45d` | `UTF-8` / default | `12` | `R$ 2.160,00` | `R$ 1.350,00` | **`R$ 810,00`** | `6` pagas • `3` glosas ANS (`R$ 540,00`) • `2` subpagtos TUSS (`R$ 90,00`) • `1` omissa (`R$ 180,00`) — **vencendo em 33 dias** |
| **Consolidado** | — | — | — | **`37`** | **`R$ 13.309,50`** | **`R$ 7.199,50`** | **`R$ 6.110,00`** | **`18` itens abertos** (`45,90%`) • Urgente `<= 7d`: **`R$ 5.300,00`** • Omissas: **`4` (`R$ 2.170,00`)** |

### Comandos de Validação (QA)
* **Backend (`pytest`):** `backend\.venv\Scripts\pytest.exe backend\tests -v`
* **Frontend (`TypeScript` & `Build`):** `cd frontend && npx tsc --noEmit && npm run build`
