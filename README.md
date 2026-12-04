# GlosaZero — Deterministic TISS Medical Billing Auditor & Appeal Engine

GlosaZero is a mission-critical B2B reconciliation platform designed for healthcare providers (clinics, diagnostic labs, day hospitals) operating under Brazil's ANS (Agência Nacional de Saúde Suplementar) regulatory standards. It programmatically reconciles outbound billing batches against insurer return statements to detect 100% of explicit denials (ANS Table 38), silent claim omissions, and contractual underpayments, generating normative TISS XML appeal batches and legal technical dossiers.

---

## Core Problem Solved

Healthcare providers frequently lose between 5% and 12% of net revenue due to three main factors:
1. **Silent Omissions:** Insurers quietly drop whole claim authorizations (`guias`) from payment statements instead of explicitly refusing them.
2. **Arbitrary Underpayment:** Unilateral reductions below agreed TUSS procedure price schedules.
3. **Tight Appeal Windows:** Burdensome manual cross-referencing between heterogenous XML encodings (`ISO-8859-1` vs. `UTF-8`) leads to missed 30-to-60-day legal appeal deadlines.

GlosaZero turns a multi-day manual billing reconciliation task into a deterministic, second-level mathematical audit with zero floating-point discrepancies.

---

## Tech Stack

### Backend Engine
- **Runtime & Framework:** Python 3.11+, FastAPI (async, lifespan events, dependency injection).
- **ORM & Data Layer:** SQLModel / SQLAlchemy 2.0 with PostgreSQL (production) or SQLite (local development).
- **XML Parsing & Security:** `defusedxml.ElementTree` (immune to XXE and Billion Laughs vulnerabilities) with namespace-agnostic and multi-encoding decoding fallbacks.
- **Serialization & Compliance:** Native `xml.etree.ElementTree` for generating valid ANS `loteRecursoGlosa` XML files, with standard MD5 epilogue hash calculation (`<ans:hash>`).
- **Document Generation:** ReportLab for generating audit dossiers and legal ANS appeal notification PDFs.

### Frontend Interface
- **Framework:** Next.js 14 (App Router), React 18, TypeScript.
- **Styling:** Tailwind CSS with an industrial, high-density data dashboard system.
- **Icons:** Lucide React.

### Infrastructure & Deployment
- **Containers:** Multi-stage Docker & Docker Compose.
- **Reverse Proxy:** Caddy with automatic ACME TLS issuance.
- **CI/Testing:** Pytest with end-to-end integration test suites.

---

## Architectural Highlights

### 1. Zero Floating-Point Currency Arithmetic
All monetary values are modeled, aggregated, and stored strictly as 64-bit integer cents (`BIGINT` / `int`). Financial rounding occurs explicitly via `ROUND_HALF_UP` only during string formatting, eliminating floating-point drift in legal claim calculations.

### 2. Multi-Encoding, Namespace-Resilient XML Ingestion
Brazilian health insurers export TISS files inconsistently using varying namespaces (`ans:`, `tiss:`, `ns2:`, or undeclared default namespaces) and encodings (`ISO-8859-1`, `windows-1252`, `UTF-8`). The parser:
- Normalizes byte streams and extracts headers without schema crashes.
- Traverses nodes using local-name wildcards.
- Extracts claim identifiers, procedure line items, approved values, and refusal codes with fail-safe precision.

### 3. Tripartite Reconciliation Engine
For every uploaded return statement against an outbound batch:
- **Explicit Glosas:** Line items flagged with ANS Table 38 denial codes are categorized into administrative, technical, or medical categories with automated legal justification templates.
- **Silent Glosas (Omissions):** Outbound authorizations missing entirely from the insurer's return statement are flagged as unacknowledged debts.
- **Underpayment Deltas:** Approved procedure values that fall below the imported contractual TUSS price rules are calculated as partial denials.

### 4. Normative TISS Appeal Generation
Generates normative `loteRecursoGlosa.xml` schemas (supporting versions `v3.05.00` and `v4.01.00`). Calculates the mandatory epilogue MD5 hash across raw element buffers according to ANS standard rules, ensuring immediate compatibility with insurer web services.

---

## Getting Started

### Prerequisites
- Docker & Docker Compose
- Node.js 18+ (for local frontend development)
- Python 3.11+ (for local backend development)

### Running via Docker Compose

```bash
# Clone the repository
git clone https://github.com/your-org/glosazero.git
cd glosazero

# Run local development containers (FastAPI + Next.js + SQLite)
docker compose up --build
```

- **Frontend:** `http://localhost:3000`
- **Backend API:** `http://localhost:8000`
- **Swagger Docs:** `http://localhost:8000/docs`

### Running Backend Locally

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Or .venv\Scripts\activate on Windows
pip install -r requirements.txt

# Run tests
pytest -v

# Start API server with auto-seed
AUTO_SEED_ON_STARTUP=true uvicorn app.main:app --reload --port 8000
```

### Running Frontend Locally

```bash
cd frontend
npm install
npm run dev
```