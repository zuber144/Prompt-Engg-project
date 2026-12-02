# Limitations and Future Scope

## Current Limitations
1. **Prompt Injection & Hallucination:** Delimiter separation, system/user roles, and grounding checks reduce risk but cannot guarantee 100% immunity against novel adversarial inputs or subtle model hallucinations.
2. **Synthetic Data Only:** All complaints (`dataset/evaluation_dataset.csv`) and transactions (`dataset/fraud_evaluation_dataset.csv`) are synthetic academic data.
3. **Provider Dependencies:** Live Groq execution requires a valid `GROQ_API_KEY`; local Ollama latency depends on local hardware.
4. **Advisory Fraud Scope:** The system never executes real banking actions, card blocks, or payment reversals.

## Future Scope
- Multi-model benchmarking across Groq-hosted Llama, Mixtral, and local Qwen3 variants.
- Embedding-based semantic similarity and automated NLI grounding verification.
- Role-based authentication (RBAC) for analyst and administrator workflows.
- Real-time streaming triage queues and webhook alerting.
