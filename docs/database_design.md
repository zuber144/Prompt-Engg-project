# Database Design

The persistence layer uses **SQLAlchemy 2.x** with **Alembic** migrations (`backend/alembic/versions/`), supporting **PostgreSQL** (`DATABASE_URL`) as primary and **SQLite** (`backend/banking_ai.db`) as development fallback.

## Tables (10 ORM Models)

1. `customers`: `id`, `customer_ref` (unique), `display_name`, `created_at`
2. `complaints`: `id`, `customer_name`, `customer_reference`, `text`, `status`, `created_at`
3. `triage_results`: `id`, `complaint_id` (FK unique -> `complaints.id`), `category`, `intent`, `priority`, `urgency`, `sentiment`, `department`, `next_action`, `missing_information` (JSON), `explanation`, `human_escalation`, `validation_passed`, `raw_response` (JSON), `created_at`
4. `transactions`: `id`, `transaction_ref` (unique), `customer_ref`, `amount`, `location`, `merchant`, `transaction_type`, `timestamp`
5. `fraud_alerts`: `id`, `transaction_id` (FK -> `transactions.id`), `risk_score` (0–100), `risk_level`, `risk_indicators` (JSON), `deterministic_indicators` (JSON), `explanation`, `supporting_evidence` (JSON), `missing_information` (JSON), `recommended_action`, `human_review_required`, `validation_passed`, `raw_response` (JSON), `created_at`
6. `prompt_templates`: `id`, `name` (unique), `description`, `created_at`
7. `prompt_versions`: `id`, `template_id` (FK -> `prompt_templates.id`), `task`, `version`, `content`, `is_active`, `created_at`
8. `llm_execution_logs`: `id`, `prompt_version_id` (FK -> `prompt_versions.id`), `task`, `provider`, `version`, `model`, `prompt`, `raw_response` (JSON), `latency_ms`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `validation_passed`, `security_test_passed`, `error`, `created_at`
9. `human_reviews`: `id`, `complaint_id` (FK -> `complaints.id`), `fraud_alert_id` (FK -> `fraud_alerts.id`), `decision`, `corrected_classification`, `comments`, `reviewer`, `created_at`
10. `evaluation_results`: `id`, `name`, `metrics` (JSON), `created_at`
