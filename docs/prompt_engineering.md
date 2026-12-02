# Zero-Shot Prompt Engineering Methodology

## 1. Zero-Shot Principle
All production and laboratory templates (`basic-v1`, `engineered-v2`) strictly adhere to **zero-shot prompting**: no worked input-output demonstrations are included in the prompts. Evaluation datasets (`dataset/evaluation_dataset.csv`) store ground-truth labels separately for offline/online scoring only.

## 2. Basic vs Engineered Zero-Shot Design
- **`basic-v1` (`BASIC_TRIAGE`, `BASIC_FRAUD`):** Minimal single-line instruction asking for JSON output. Serves as the academic baseline.
- **`engineered-v2` (`ENGINEERED_TRIAGE_V2`, `ENGINEERED_FRAUD_V2`):** Incorporates:
  1. **Role Prompting:** Cautious banking triage assistant / advisory fraud analyst.
  2. **Context Prompting:** Clarifies synthetic domain and untrusted nature of user text.
  3. **Instruction Prompting:** Enumerates required analytical steps.
  4. **Constraint-Based Prompting:** Restricts enums (`ComplaintCategory`, `Priority`, `Urgency`, `Sentiment`, `risk_level`).
  5. **Negative Prompting:** Prohibits few-shot examples, fabricated IDs/amounts, confirmed-fraud claims, and transaction-blocking recommendations.
  6. **Structured Output Prompting:** Provides exact JSON key skeleton validated by Pydantic v2 (`extra="forbid"`).
  7. **Untrusted Input Separation:** `split_system_user()` sends system instructions in the `system` role and wraps untrusted data in `<untrusted_input>...</untrusted_input>` in the `user` role.
