# Remaining Work Plan

**Project:** Zero-Shot Prompt Architecture for Automated Support Triage & Fraud Detection  
**Audit Date:** 2026-11-29

---

## P0: Critical Issues Preventing Full Operation

| Task ID | Description | Status | Relevant Files | Dependencies | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| **P0-1** | Fix `.env` resolution & configure PostgreSQL connection | NOT STARTED | `backend/app/core/config.py`, `.env`, `.env.example` | Local PostgreSQL service running | `Settings` loads root `.env`; `banking_ai` DB connects on PostgreSQL and creates/reads all 10 tables. |
| **P0-2** | Implement Groq API integration & LLM provider abstraction (keep Ollama optional) | NOT STARTED | `backend/requirements.txt`, `backend/app/core/config.py`, `backend/app/services/prompt_engine.py` | `GROQ_API_KEY` in `.env` | Provider factory supports `groq` (primary) and `ollama` (optional); JSON mode + Pydantic validation work on Groq. |
| **P0-3** | Fix LLM connection/timeout handling & add retry mechanism | BROKEN | `backend/app/services/prompt_engine.py` | P0-2 | Explicit timeouts set; `ConnectError`/`TimeoutError`/API errors caught cleanly (HTTP 502/503, never 500); bounded retries on transient errors. |
| **P0-4** | Fix Fraud task in Prompt Lab UI & duplicate `transaction_id` 500 error | BROKEN | `frontend/src/App.jsx`, `backend/app/api/routes.py` | None | Prompt Lab sends valid transaction JSON for `fraud` task; duplicate `transaction_ref` returns 409 or unique IDs are generated. |

---

## P1: Essential Missing Functionality

| Task ID | Description | Status | Relevant Files | Dependencies | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| **P1-1** | Add Alembic initialization and baseline migration | NOT STARTED | `backend/alembic/` | P0-1 | `alembic upgrade head` manages schema cleanly without destructive resets. |
| **P1-2** | Implement Complaint History & Transaction Analysis pages in Frontend | NOT STARTED | `frontend/src/App.jsx` (and page components) | None | Users can browse/filter `GET /api/complaints`, inspect `GET /api/complaints/{id}`, and view `GET /api/fraud/alerts`. |
| **P1-3** | Complete Human Review Center & Triage/Fraud UI fields | PARTIALLY COMPLETE | `frontend/src/App.jsx` | P1-2 | Reviews can link `complaint_id` or `fraud_alert_id` and record `corrected_classification`; Triage supports optional customer fields; Fraud displays all evidence fields. |
| **P1-4** | Add System Settings page & live `/api/health` status indicator | NOT STARTED | `backend/app/api/routes.py`, `frontend/src/App.jsx` | P0-2 | `/api/health` reports DB type/status and active LLM provider/model; header badge reflects live state. |
| **P1-5** | Add structured application logging, rate limiting (`slowapi`), & explicit response schemas | PARTIALLY COMPLETE | `backend/app/main.py`, `backend/app/api/routes.py`, `backend/app/schemas/schemas.py` | None | Python `logging` active; `slowapi` limits LLM endpoints; `GET /api/complaints/{id}` uses Pydantic `response_model`. |
| **P1-6** | Standardize Frontend loading, error, and success states | PARTIALLY COMPLETE | `frontend/src/App.jsx` | None | All forms disable submit while loading, show spinner, handle errors, and show success feedback. |

---

## P2: Important Academic & Prompt Engineering Features

| Task ID | Description | Status | Relevant Files | Dependencies | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| **P2-1** | Implement Prompt Comparison endpoint & UI (`basic-v1` vs `engineered-v2`) | NOT STARTED | `backend/app/api/routes.py`, `frontend/src/App.jsx` | P0-2 | Side-by-side comparison executes both versions on identical input and displays outputs, validation status, and latency. |
| **P2-2** | Seed DB prompt templates, add version CRUD & execution history UI | PARTIALLY COMPLETE | `backend/app/api/routes.py`, `backend/app/models/models.py`, `frontend/src/App.jsx` | P0-1 | `prompt_templates` and `prompt_versions` populated; execution history viewable via `/api/prompts/history` and UI. |
| **P2-3** | Expand synthetic complaint & transaction datasets with full ground-truth labels | PARTIALLY COMPLETE | `backend/dataset_generate.py`, `dataset/` | None | Diverse, realistic synthetic complaints (with category/priority/sentiment/department labels) and synthetic transactions (normal + anomalous). |
| **P2-4** | Implement Evaluation Runner (`POST /api/evaluation/run`) & Evaluation Results UI | NOT STARTED | `backend/app/evaluation/`, `backend/app/api/routes.py`, `frontend/src/App.jsx` | P0-2, P2-3 | Runs `basic-v1` vs `engineered-v2` on dataset; computes accuracy, precision, recall, F1, JSON validity rate, latency, injection resistance; saves to `evaluation_results` and renders in UI. |
| **P2-5** | Strengthen Prompt Injection separation, PII redaction, & grounding checks | PARTIALLY COMPLETE | `backend/app/services/prompt_engine.py`, `backend/app/prompts/templates.py` | P0-2 | System/user message separation with delimiters; email/phone/IBAN redaction; expanded injection patterns. |
| **P2-6** | Enhance Fraud Engine with DB customer history & rolling velocity checks | PARTIALLY COMPLETE | `backend/app/services/risk_engine.py`, `backend/app/api/routes.py` | P0-1 | Queries prior `Transaction` rows for `customer_ref` to compute rolling velocity and numeric risk score (0–100) while keeping LLM strictly advisory. |
| **P2-7** | Expand Pytest unit, API integration, and E2E test suites | PARTIALLY COMPLETE | `backend/tests/` | P0-2, P0-3 | Unit tests for redaction/schemas/mocked LLM, FastAPI `TestClient` integration tests for all routes, and E2E verification. |

---

## P3: UI Improvements, Documentation & Optional Enhancements

| Task ID | Description | Status | Relevant Files | Dependencies | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- |
| **P3-1** | Configure Tailwind CSS & `react-router-dom` (or clean up unused packages) | PARTIALLY COMPLETE | `frontend/package.json`, `frontend/vite.config.js`, `frontend/src/` | None | Consistent styling and URL-based navigation. |
| **P3-2** | Complete academic documentation (Architecture, DB Design, Prompt Engg, Testing & Eval reports) | PARTIALLY COMPLETE | `README.md`, `docs/*.md` | P2-4, P2-7 | Full diagrams, ER schema, prompt methodology, real evaluation metrics, and test report documented. |

---

## Suggested Implementation Sequence

1. **Foundation (P0-1 -> P0-2 -> P0-3):** Fix `.env` loading + PostgreSQL, add Groq API provider abstraction + timeouts/retries.
2. **Stabilize Core Flows (P0-4 -> P1-1 -> P1-5 -> P1-6):** Fix Prompt Lab fraud input, duplicate transaction handling, Alembic baseline, logging/rate-limiting, and UI loading/error states.
3. **Complete Missing UI & Fraud Depth (P1-2 -> P1-3 -> P1-4 -> P2-6):** Add Complaint History, Transaction Analysis, full Human Review linking, System Settings, and DB-backed fraud velocity.
4. **Academic Core (P2-5 -> P2-1 -> P2-2 -> P2-3 -> P2-4):** Harden injection separation, build Prompt Comparison, seed version history, expand datasets, and implement the Evaluation Runner + Results UI.
5. **Verification & Documentation (P2-7 -> P3-1 -> P3-2):** Comprehensive test suite, real evaluation run, and final academic documentation.
