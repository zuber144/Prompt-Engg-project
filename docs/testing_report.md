# Testing Report

## Test Suites
- **Backend (`backend/tests/`):**
  - `test_config_and_db.py`: `.env` placeholder detection, SQLite fallback, PostgreSQL URL parsing.
  - `test_prompt_security.py`: Prompt injection regex detection, PII redaction (cards, phones, emails, IBANs), whitespace preprocessing, JSON fence extraction, system/user delimiter separation, grounding checks, Pydantic `extra="forbid"` validation.
  - `test_llm_provider.py`: Provider factory, Groq mocked response & token capture, missing key 503 error, Ollama mocked response & `httpx.ConnectError` 503 handling.
  - `test_risk_engine.py`: Location change <= 30m, 5x amount spike, customer history velocity, unseen merchant, and 0–100 risk score calculation.
  - `test_api_integration.py`: End-to-end FastAPI `TestClient` flow with isolated temporary SQLite DB and mocked LLM provider covering `/api/health`, `/api/complaints/analyze`, `/api/complaints`, `/api/fraud/analyze` (including 409 duplicate handling), `/api/transactions`, `/api/prompts/compare`, `/api/prompts/history`, `/api/reviews`, `/api/evaluation/run`, and `/api/analytics/dashboard`.
- **Frontend (`frontend/`):**
  - `npm run lint` (`oxlint`)
  - `npm run build` (`vite build`)
