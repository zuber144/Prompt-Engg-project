# Bugs, Issues, and Resolution Log

**Project:** Zero-Shot Prompt Architecture for Automated Support Triage & Fraud Detection  
**Updated:** 2026-11-29

---

## Resolved Issues (Fixed in This Session)

1. **No Groq API Integration** -> **RESOLVED:** Installed `groq-1.7.0`, added `GroqProvider` & `OllamaProvider` abstraction in `backend/app/services/llm_provider.py`, and verified via mocked unit/integration tests.
2. **Unhandled LLM Connection / Timeout Exceptions (500)** -> **RESOLVED:** Added explicit `llm_timeout`, bounded exponential backoff retries (`llm_max_retries`), and safe HTTP 502/503 error responses.
3. **`.env` Path Mismatch** -> **RESOLVED:** `backend/app/core/config.py` now resolves project root `.env` regardless of working directory.
4. **Broken Fraud Task in Prompt Lab UI** -> **RESOLVED:** `PromptLab.jsx` now provides a JSON transaction editor for the `fraud` task.
5. **Duplicate `transaction_id` 500 `IntegrityError`** -> **RESOLVED:** `POST /api/fraud/analyze` returns HTTP `409 Conflict` on duplicate `transaction_ref`, and `FraudDetection.jsx` auto-generates unique transaction IDs.
6. **Evaluation Runner HTTP 501** -> **RESOLVED:** Implemented `backend/app/evaluation/runner.py` with `scikit-learn` / `pandas` / `numpy` metrics and `EvaluationResults.jsx` UI.
7. **Hardcoded `"Ollama connected"` Header** -> **RESOLVED:** `App.jsx` now fetches live `/api/health` status (`provider`, `active_model`, `database_backend`).
8. **Untrusted Input Role Separation** -> **RESOLVED:** `split_system_user()` separates system instructions from `<untrusted_input>` user data.
9. **Missing Alembic Migrations** -> **RESOLVED:** Added `alembic.ini`, `env.py`, and `efe84e1a5ea9_initial_schema.py` (verified on fresh DB and stamped on `banking_ai.db`).
10. **Frontend Lint Warnings** -> **RESOLVED:** `npm run lint` (`oxlint`) passes with **0 warnings and 0 errors**.

---

## Remaining External Configuration Blockers (Require User Credentials)

1. **`GROQ_API_KEY` Not Yet Supplied:** Live Groq API calls and live evaluation runs return HTTP 503 until `GROQ_API_KEY` is set in `.env`.
2. **PostgreSQL Credentials Not Yet Supplied:** Root `.env` still has `CHANGE_ME` in `DATABASE_URL`, so SQLite fallback (`banking_ai.db`) remains active until valid PostgreSQL credentials are entered.
