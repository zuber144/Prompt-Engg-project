# Project Handover Document (Post-Completion)

**Project:** Zero-Shot Prompt Architecture for Automated Support Triage & Fraud Detection  
**Updated:** 2026-11-29  

---

## 1. Current Verification Status

- **Backend Tests (`python -m pytest tests -v`):** **18 / 18 passed** in 15.44s (unit tests + FastAPI `TestClient` integration tests with mocked LLM).
- **Frontend Lint (`npm run lint`):** **0 warnings, 0 errors** across 15 files.
- **Frontend Build (`npm run build`):** **Succeeded** in 2.21s.
- **Alembic Migration (`alembic upgrade head`):** Verified on fresh SQLite DB and stamped at `efe84e1a5ea9 (head)` on `banking_ai.db` without data loss.

---

## 2. How to Run

### Step 1: Configure `.env` (at `d:\Projects\Prompt-Engg-project\.env`)
Set:
- `GROQ_API_KEY` (your Groq API key)
- `LLM_PROVIDER=groq` (or `ollama` for local)
- `DATABASE_URL=postgresql+psycopg://postgres:<your-password>@127.0.0.1:5432/banking_ai` (optional; falls back to SQLite if `CHANGE_ME` remains)

### Step 2: Start Backend & Frontend
```powershell
# Terminal 1 - Backend
cd D:\Projects\Prompt-Engg-project\backend
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 - Frontend
cd D:\Projects\Prompt-Engg-project\frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173` in your browser and run a live experiment from the **Evaluation Results** page.
