# Project Architecture

**Project:** Zero-Shot Prompt Architecture for Automated Support Triage & Fraud Detection  
**Audit Date:** 2026-11-29

---

## 1. High-Level Architecture

The application is a two-tier web prototype with a React single-page frontend communicating over HTTP/JSON with a FastAPI backend, backed by SQLAlchemy (SQLite fallback active, PostgreSQL supported) and an LLM service (currently Ollama only; Groq API planned as primary).

```text
+-------------------------------------------------------------------+
|                     Frontend (React 19 + Vite 8)                  |
|  App.jsx: Overview | Triage | Fraud Detection | Prompt Lab | Rev  |
|  axios baseURL: http://127.0.0.1:8000/api                         |
+---------------------------------+---------------------------------+
                                  | HTTP / JSON (CORS: 5173)
                                  v
+-------------------------------------------------------------------+
|                      Backend (FastAPI + Uvicorn)                  |
|  app/main.py -> app/api/routes.py (/api/*)                        |
|  - Schemas: Pydantic v2 (TriageOutput, FraudOutput, inputs)       |
|  - Security: redact_sensitive_text(), contains_prompt_injection() |
|  - Rules: analyze_fraud_rules(), deterministic_risk()             |
|  - Prompt Engine: Jinja2 templates -> LLM -> extract_json()       |
+----------------+---------------------------------+----------------+
                 |                                 |
                 v                                 v
+---------------------------------+   +-----------------------------+
|   Database (SQLAlchemy 2.x)     |   |   LLM Provider              |
|   - Active: sqlite:///banking_ai|   |   - Implemented: Ollama     |
|   - Target: PostgreSQL 16/18    |   |     (127.0.0.1:11434)       |
|   - 10 ORM Tables               |   |   - Missing: Groq API       |
+---------------------------------+   +-----------------------------+
```

---

## 2. Technology Stack

| Layer | Implemented | Configured / Unused | Missing (Planned) |
| --- | --- | --- | --- |
| **Frontend** | React 19.3.1, Vite 8.3.8, Axios 1.21.1, Lucide React, Recharts 3.11.1, custom CSS (`App.css`) | `tailwindcss`, `@tailwindcss/vite`, `react-router-dom` | Tailwind config, multi-page routing, Complaint History, Prompt Comparison, Evaluation & Settings pages |
| **Backend** | Python 3.12.7, FastAPI, Uvicorn, Pydantic v2, Jinja2 | `slowapi`, `pandas`, `numpy`, `scikit-learn` | Structured logging, rate limiting, evaluation runner |
| **LLM** | `ollama` Python SDK (`qwen3-nothink:latest` default) | — | `groq` SDK, provider abstraction, retry/timeout handling |
| **Database** | SQLAlchemy 2.x, SQLite (`backend/banking_ai.db`) | `psycopg[binary]`, `alembic` (empty `versions/`) | Live PostgreSQL connection, Alembic `alembic.ini` & migrations |
| **Testing** | `pytest` 8.3.4 (4 unit tests), `oxlint` (frontend) | `httpx` | FastAPI integration tests, E2E tests |

---

## 3. Component Inventory

### Frontend (`frontend/src/App.jsx`)
- **Navigation:** State-based (`page` state) across 5 views: `Overview`, `Triage`, `Fraud Detection`, `Prompt Lab`, `Human Review`.
- **API Client:** Single `axios` instance pointing to `http://127.0.0.1:8000/api` with `120000ms` timeout.

### Backend (`backend/app/`)
- **`main.py`:** FastAPI app, CORS middleware (`settings.cors_origins`), startup `Base.metadata.create_all(bind=engine)`, includes `router`.
- **`core/config.py`:** `Settings(BaseSettings)` with `database_url`, `ollama_host`, `ollama_model`, `cors_origins`.
- **`database/session.py`:** `Base`, `engine`, `SessionLocal`, `get_db()`.
- **`models/models.py`:** 10 ORM models: `Customer`, `Complaint`, `TriageResult`, `Transaction`, `FraudAlert`, `PromptTemplate`, `PromptVersion`, `LLMExecutionLog`, `HumanReview`, `EvaluationResult`.
- **`schemas/schemas.py`:** `ComplaintCategory`, `Priority`, `Urgency`, `Sentiment`, `TriageOutput`, `ComplaintInput`, `TransactionInput`, `FraudOutput`, `PromptExecute`, `ReviewInput`.
- **`prompts/templates.py`:** `BASIC_TRIAGE`, `ENGINEERED_TRIAGE_V2`, `BASIC_FRAUD`, `ENGINEERED_FRAUD_V2` in `TEMPLATES` dict.
- **`services/prompt_engine.py`:** `contains_prompt_injection`, `redact_sensitive_text`, `extract_json`, `execute_prompt`.
- **`services/risk_engine.py`:** `analyze_fraud_rules`, `deterministic_risk`.
- **`evaluation/` & `utils/`:** Empty directories.

### API Endpoints (`backend/app/api/routes.py`)
| Method | Path | Purpose | Status |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Health check | Verified 200 |
| `POST` | `/api/complaints/analyze` | Redact, run triage prompt, validate, persist | Implemented (needs live LLM) |
| `GET` | `/api/complaints` | List complaints + summary triage | Verified 200 |
| `GET` | `/api/complaints/{complaint_id}` | Get complaint + full triage | Verified 200 |
| `POST` | `/api/fraud/analyze` | Run deterministic rules + fraud prompt, persist | Implemented (needs live LLM) |
| `GET` | `/api/fraud/alerts` | List fraud alerts | Verified 200 |
| `POST` | `/api/prompts/execute` | Execute prompt template and log | Implemented (needs live LLM) |
| `GET` | `/api/prompts` | List templates/versions (hardcoded fallback) | Verified 200 |
| `POST` | `/api/reviews` | Record human analyst review | Implemented |
| `GET` | `/api/reviews` | List human reviews | Verified 200 |
| `POST` | `/api/evaluation/run` | Run prompt evaluation | Returns 501 Not Implemented |
| `GET` | `/api/evaluation/results` | List evaluation results | Verified 200 |
| `GET` | `/api/analytics/dashboard` | Aggregate KPIs and distributions | Verified 200 |

---

## 4. Data Flows

### Support Triage Flow
1. User submits complaint text in `Triage` -> `POST /api/complaints/analyze`.
2. `redact_sensitive_text()` masks 12–19 digit card numbers and `XXXXXX-XXXX` IDs.
3. `Complaint` row is flushed to DB; `execute_prompt("triage", "engineered-v2", {"text": text})` renders Jinja2 template and calls `ollama.Client.chat(format="json", temperature=0)`.
4. `extract_json()` parses response; `TriageOutput.model_validate()` validates schema (`extra="forbid"`).
5. On success, `TriageResult` and `LLMExecutionLog` are committed; on validation failure, DB rolls back and returns HTTP 502.

### Fraud Risk Analysis Flow
1. User submits synthetic transaction in `Fraud` -> `POST /api/fraud/analyze`.
2. `analyze_fraud_rules()` computes Python deterministic indicators (amount 5x/0.02x, >=50,000 threshold, location change <=30m, interval <=10m); `deterministic_risk()` computes categorical hint.
3. `Transaction` row is flushed; `execute_prompt("fraud", "engineered-v2", data, indicators)` calls LLM for contextual explanation (advisory only).
4. `FraudOutput.model_validate()` validates response; `FraudAlert` and `LLMExecutionLog` are committed.
