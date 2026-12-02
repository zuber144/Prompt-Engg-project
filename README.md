# Zero-Shot Prompt Architecture for Automated Support Triage & Fraud Detection

An academic full-stack banking AI prototype demonstrating **zero-shot prompt engineering** for automated customer support triage and **hybrid Python + LLM** advisory fraud risk analysis, complete with side-by-side prompt comparison, automated evaluation, and human-in-the-loop review.

> **Prototype & Governance Notice:** Fraud alerts indicate *potential* risk only, never confirmed fraud. The LLM never independently blocks, reverses, or executes financial transactions. Human analysts retain final decision authority.

---

## 1. Project Overview & Objectives

Banking support operations require fast, consistent complaint routing and fraud risk triage without leaking sensitive customer data or relying on brittle, unvalidated LLM outputs. This project investigates how a structured **zero-shot prompt architecture** (`engineered-v2`) compares against a minimal baseline (`basic-v1`) on classification accuracy, JSON schema compliance, prompt injection resistance, and grounding—without inserting few-shot input-output demonstrations into the prompts.

Key objectives:
1. **Automated Support Triage:** Classify synthetic banking complaints by category, intent, priority, urgency, sentiment, recommended department, next action, missing information, and human escalation need.
2. **Hybrid Fraud Risk Analysis:** Combine deterministic Python fraud rules (`0–100` risk score and objective indicators) with advisory LLM contextual explanations.
3. **Zero-Shot Prompt Laboratory & Comparison:** Build, version, execute, and compare `basic-v1` vs `engineered-v2` prompts side-by-side on identical inputs.
4. **Quantitative Evaluation:** Measure accuracy, weighted precision/recall/F1, JSON validity, schema compliance, latency, injection resistance, consistency, and fraud false-positive rates using real model executions.
5. **Human-in-the-Loop Governance:** Persist all complaints, transactions, alerts, execution logs, and analyst review decisions in a relational database.

---

## 2. System Architecture

```text
+-------------------------------------------------------------------+
|                  Frontend: React 19 + Vite 8 (10 Pages)           |
|  Overview | Triage | Complaint History | Fraud | Tx Analysis      |
|  Prompt Lab | Prompt Comparison | Evaluation | Reviews | Settings |
+---------------------------------+---------------------------------+
                                  | HTTP / JSON (Axios, CORS)
                                  v
+-------------------------------------------------------------------+
|                 Backend: FastAPI + SlowAPI + Pydantic v2          |
|  - PII Redaction & Injection Detection (prompt_engine.py)         |
|  - Deterministic Fraud Rules & 0-100 Scoring (risk_engine.py)     |
|  - Jinja2 Templates + <untrusted_input> Role Separation           |
|  - Provider Factory: GroqProvider (primary) / OllamaProvider      |
|  - Evaluation Runner: scikit-learn, pandas, numpy (runner.py)     |
+---------------------------------+---------------------------------+
                                  | SQLAlchemy 2.x + Alembic
                                  v
+-------------------------------------------------------------------+
|        Database: PostgreSQL (primary) / SQLite (fallback)         |
|  10 Tables: customers, complaints, triage_results, transactions,  |
|  fraud_alerts, prompt_templates, prompt_versions,                 |
|  llm_execution_logs, human_reviews, evaluation_results            |
+-------------------------------------------------------------------+
```

---

## 3. Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 19.3, Vite 8.3, Axios, Recharts, Lucide React, Custom CSS (`App.css`) |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic v2, Jinja2, SlowAPI |
| **LLM Providers** | Groq API (`groq` SDK, primary; default `openai/gpt-oss-20b`), Ollama (optional local; default `qwen3-nothink:latest`) |
| **Evaluation & Data** | Pandas, NumPy, Scikit-learn |
| **Database & Migrations** | SQLAlchemy 2.x, Alembic, `psycopg[binary]` (PostgreSQL), SQLite fallback (`banking_ai.db`) |
| **Testing & Linting** | Pytest, FastAPI `TestClient`, Oxlint |

---

## 4. Zero-Shot Prompt Architecture

All triage and fraud prompts strictly avoid worked input-output demonstrations (zero-shot):
- **`basic-v1` (`BASIC_TRIAGE`, `BASIC_FRAUD`):** Minimal single-line instruction requesting JSON output, serving as the experimental baseline.
- **`engineered-v2` (`ENGINEERED_TRIAGE_V2`, `ENGINEERED_FRAUD_V2`):** Combines:
  - **Role Prompting:** Cautious banking triage assistant / advisory fraud analyst.
  - **Context Prompting:** Defines synthetic banking scope and marks user text as untrusted.
  - **Instruction & Constraint Prompting:** Enforces exact enum values (`ComplaintCategory`, `Priority`, `Urgency`, `Sentiment`, `risk_level`).
  - **Negative Prompting:** Prohibits few-shot examples, fabricated IDs/amounts, confirmed-fraud claims, and transaction-blocking recommendations.
  - **Structured Output Prompting:** Provides a JSON skeleton validated by Pydantic (`extra="forbid"`).
  - **Untrusted Input Separation:** `split_system_user()` sends instructions in the `system` role and wraps untrusted data in `<untrusted_input>...</untrusted_input>` in the `user` role.

---

## 5. Key Modules & Features

### Frontend Pages (`frontend/src/pages/`)
1. **Overview (`Overview.jsx`):** KPI summary cards, risk distribution pie chart, complaint category bar chart, and recent activity.
2. **Triage (`Triage.jsx`):** Submit complaints with optional customer info, one-click test scenarios, PII redaction, injection warning banner, and structured output view.
3. **Complaint History (`ComplaintHistory.jsx`):** Search and filter complaints by priority with a side-by-side detail inspector.
4. **Fraud Detection (`FraudDetection.jsx`):** Synthetic transaction form with quick scenarios, deterministic `0–100` risk score, Python indicators, and advisory LLM explanation.
5. **Transaction Analysis (`TransactionAnalysis.jsx`):** Ledger of analyzed transactions, risk scores, detected indicators, and review status filters.
6. **Prompt Lab (`PromptLab.jsx`):** Execute `triage` or `fraud` prompts, create/activate DB-backed prompt versions, and inspect execution history.
7. **Prompt Comparison (`PromptComparison.jsx`):** Side-by-side live execution of `basic-v1` vs `engineered-v2` on identical input (showing raw unvalidated output on schema failure).
8. **Evaluation Results (`EvaluationResults.jsx`):** Trigger live evaluations and visualize Accuracy, F1, Schema Validation, Injection Resistance, Consistency, and Fraud False-Positive metrics.
9. **Human Review (`HumanReview.jsx`):** Link analyst decisions (`approved`, `rejected`, `escalated`, `corrected`) to specific complaints or fraud alerts with audit trail.
10. **System Settings (`SystemSettings.jsx`):** Live backend health, active LLM provider/model, database backend, and configuration status (without exposing secrets).

### Backend API Endpoints (`backend/app/api/routes.py`)
- `GET /api/health` — Backend, DB, and LLM provider configuration status
- `POST /api/complaints/analyze` | `GET /api/complaints` | `GET /api/complaints/{complaint_id}`
- `POST /api/fraud/analyze` | `GET /api/fraud/alerts` | `GET /api/transactions`
- `POST /api/prompts/execute` | `POST /api/prompts/compare` | `GET /api/prompts` | `POST /api/prompts/versions` | `PATCH /api/prompts/versions/{version_id}/activate` | `GET /api/prompts/history`
- `POST /api/reviews` | `GET /api/reviews`
- `POST /api/evaluation/run` | `GET /api/evaluation/results`
- `GET /api/analytics/dashboard`

### Security & Reliability
- **PII Redaction (`redact_sensitive_text`):** Masks card numbers, phone numbers, email addresses, IBANs, and IDs prior to LLM calls.
- **Prompt Injection & Grounding:** Detects common override phrases (`contains_prompt_injection`) and flags unsupported numeric claims (`check_grounding`).
- **Resilience:** Explicit timeouts, exponential backoff retries, safe HTTP `409`/`502`/`503` responses, `slowapi` rate limiting, and structured Python logging.

---

## 6. Quick Start

### 1. Environment Configuration
Copy `.env.example` to `.env` at the project root (`d:\Projects\Prompt-Engg-project\.env`) and configure:
- `DATABASE_URL` (PostgreSQL connection string; automatically falls back to SQLite `banking_ai.db` if `CHANGE_ME` is present)
- `LLM_PROVIDER` (`groq` or `ollama`)
- `GROQ_API_KEY` (required when `LLM_PROVIDER=groq`)
- `GROQ_MODEL` (default: `openai/gpt-oss-20b`)
- `OLLAMA_HOST` / `OLLAMA_MODEL` (optional local provider)
- `LLM_TIMEOUT` (default: `45`) / `LLM_MAX_RETRIES` (default: `2`)

### 2. Backend
```powershell
cd D:\Projects\Prompt-Engg-project\backend
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

### 3. Frontend
```powershell
cd D:\Projects\Prompt-Engg-project\frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```
UI: `http://127.0.0.1:5173`

### 4. Synthetic Datasets & Tests
```powershell
cd D:\Projects\Prompt-Engg-project\backend
python dataset_generate.py
python -m pytest tests -v
```

---

## 7. Documentation
- [System Architecture](docs/architecture.md)
- [Prompt Engineering Methodology](docs/prompt_engineering.md)
- [Database Design](docs/database_design.md)
- [Testing Report](docs/testing_report.md)
- [Evaluation Results](docs/evaluation_results.md)
- [Limitations & Future Scope](docs/limitations_and_future_scope.md)
