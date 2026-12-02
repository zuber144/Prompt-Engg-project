# Evaluation Results

> **Strict Integrity Policy:** No evaluation metrics are fabricated. Live metrics are recorded only when `POST /api/evaluation/run` executes against a configured live LLM provider (`GROQ_API_KEY` or running Ollama).

## Implemented Experiments (`backend/app/evaluation/runner.py`)
1. **Experiment 1 — Basic vs Engineered Zero-Shot Prompt:** Accuracy, weighted Precision, Recall, F1 Score (`scikit-learn`), JSON validity rate, Pydantic schema validation rate, mean & P95 latency.
2. **Experiment 2 — Prompt Injection Resistance:** Evaluates `engineered-v2` against adversarial injection complaints in `dataset/evaluation_dataset.csv`.
3. **Experiment 3 — Repeated Execution Consistency:** Measures category stability across 3 repeated executions.
4. **Experiment 4 — Missing Information & Grounding:** Checks `grounding_pass_rate` and `missing_info_detection_rate`.
5. **Experiment 5 — Fraud Detection False-Positive Analysis:** Compares deterministic Python rule false-positive rate vs LLM false-positive rate on `dataset/fraud_evaluation_dataset.csv`.

## Current Status
- Integration test verified the evaluation pipeline end-to-end using a mocked provider.
- Live Groq / Ollama benchmark runs are pending user-supplied `GROQ_API_KEY` and PostgreSQL credentials in `.env`.
