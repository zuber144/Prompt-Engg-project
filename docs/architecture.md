# System Architecture

## 1. Problem Statement & Objectives
Banking support teams face high complaint volumes and subtle fraud signals that require rapid triage without sacrificing auditability or safety. This project investigates whether a structured **zero-shot prompt architecture** outperforms naive basic prompts in classification accuracy, JSON schema reliability, and prompt injection resistance, while pairing deterministic Python fraud rules with advisory LLM explanations.

## 2. Proposed System
```text
[React 19 + Vite 8 UI (10 Pages)]
        |  HTTP/JSON (Axios, CORS)
        v
[FastAPI + SlowAPI + Pydantic v2]
   |---> [PII Redaction & Injection Detector]
   |---> [Deterministic Python Fraud Engine (0-100 Score)]
   |---> [Jinja2 Prompt Engine + System/User Delimiters]
   |         |---> [GroqProvider (Primary)] / [OllamaProvider (Local)]
   |---> [Evaluation Runner (scikit-learn, pandas, numpy)]
        |
        v
[SQLAlchemy 2.x + Alembic -> PostgreSQL (or SQLite fallback)]
```

## 3. Why Hybrid Python Rules + LLM?
- **Deterministic Rules (`risk_engine.py`):** Provide reproducible, auditable, zero-latency thresholds (5x amount spikes, 50,000 unit threshold, <30m location jumps, rolling customer velocity) that never hallucinate numbers.
- **LLM Contextual Analysis:** Explains *why* indicators may be suspicious, identifies missing investigation evidence, and drafts human-readable summaries without ever executing banking actions.
