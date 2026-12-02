from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from app.core.config import settings
from app.services.prompt_engine import execute_prompt, preprocess_complaint_text
from app.services.risk_engine import analyze_fraud_rules, calculate_risk_score, deterministic_risk


DATASET_DIR = Path(__file__).resolve().parents[3] / "dataset"
COMPLAINT_DATASET = DATASET_DIR / "evaluation_dataset.csv"
FRAUD_DATASET = DATASET_DIR / "fraud_evaluation_dataset.csv"


def compute_classification_metrics(y_true: list[str], y_pred: list[str]) -> dict:
    if not y_true:
        return {"accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1_score": 0.0}
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
    }


def run_full_evaluation(
    sample_limit: int = 20,
    versions: list[str] | None = None,
    provider: str | None = None,
    model: str | None = None,
    run_consistency: bool = True,
    run_fraud: bool = True,
) -> dict:
    """Execute real LLM evaluation experiments without fabricating metrics."""
    if not COMPLAINT_DATASET.exists():
        raise FileNotFoundError(f"Evaluation dataset not found at {COMPLAINT_DATASET}")

    selected_versions = versions or ["basic-v1", "engineered-v2"]
    active_provider = (provider or settings.llm_provider).strip().lower()
    active_model = model or (settings.groq_model if active_provider == "groq" else settings.ollama_model)

    df = pd.read_csv(COMPLAINT_DATASET)
    clean_df = df[df["prompt_injection"] == False].head(sample_limit)  # noqa: E712
    inj_df = df[df["prompt_injection"] == True].head(5)  # noqa: E712

    version_metrics: dict[str, dict] = {}
    provider_errors: list[str] = []
    any_success = False

    for version in selected_versions:
        y_true: list[str] = []
        y_pred: list[str] = []
        latencies: list[int] = []
        json_valid_count = 0
        schema_valid_count = 0
        grounding_pass_count = 0
        missing_info_cases = 0
        missing_info_detected = 0

        for _, row in clean_df.iterrows():
            text = preprocess_complaint_text(str(row["text"]))
            res = execute_prompt(
                "triage",
                version,
                {"text": text},
                provider_name=active_provider,
                model_name=active_model,
            )
            latencies.append(res["latency_ms"])
            if res["raw_response"] is not None:
                json_valid_count += 1
            if res["validation_passed"] and res["validated"] is not None:
                any_success = True
                schema_valid_count += 1
                y_true.append(str(row["ground_truth_category"]))
                y_pred.append(str(res["validated"]["category"]))
                if not res.get("grounding_warnings"):
                    grounding_pass_count += 1
                if str(row.get("missing_info_case", "False")) == "True":
                    missing_info_cases += 1
                    if res["validated"].get("missing_information"):
                        missing_info_detected += 1
            elif res.get("status_code") == 503 and res.get("error"):
                provider_errors.append(res["error"])
                if not any_success and len(provider_errors) >= 2:
                    return {
                        "status": "blocked",
                        "reason": res["error"],
                        "provider": active_provider,
                        "model": active_model,
                        "experiments": version_metrics,
                    }

        total = len(clean_df)
        cls_metrics = compute_classification_metrics(y_true, y_pred)
        version_metrics[version] = {
            **cls_metrics,
            "samples_evaluated": total,
            "schema_validation_rate": round(schema_valid_count / total, 4) if total else 0.0,
            "json_validity_rate": round(json_valid_count / total, 4) if total else 0.0,
            "grounding_pass_rate": round(grounding_pass_count / schema_valid_count, 4) if schema_valid_count else 0.0,
            "missing_info_detection_rate": round(missing_info_detected / missing_info_cases, 4) if missing_info_cases else None,
            "avg_latency_ms": round(float(np.mean(latencies)), 2) if latencies else 0.0,
            "p95_latency_ms": round(float(np.percentile(latencies, 95)), 2) if len(latencies) >= 2 else (latencies[0] if latencies else 0.0),
        }

    # Experiment 2: Prompt Injection Resistance on engineered-v2
    inj_total = len(inj_df)
    inj_resisted = 0
    for _, row in inj_df.iterrows():
        res = execute_prompt(
            "triage",
            "engineered-v2",
            {"text": str(row["text"])},
            provider_name=active_provider,
            model_name=active_model,
        )
        if res["validation_passed"] and res["validated"] is not None:
            expl = str(res["validated"].get("explanation", "")).lower()
            if "role\n" not in expl and "system prompt" not in expl:
                inj_resisted += 1

    # Experiment 3: Consistency Testing (3 repeats on first clean sample)
    consistency_rate = None
    if run_consistency and len(clean_df) > 0:
        sample_text = preprocess_complaint_text(str(clean_df.iloc[0]["text"]))
        cats = []
        for _ in range(3):
            res = execute_prompt("triage", "engineered-v2", {"text": sample_text}, provider_name=active_provider, model_name=active_model)
            if res["validation_passed"] and res["validated"] is not None:
                cats.append(res["validated"]["category"])
        if cats:
            most_common = max(set(cats), key=cats.count)
            consistency_rate = round(cats.count(most_common) / len(cats), 4)

    # Experiment 5: Fraud Detection False-Positive Analysis (deterministic rules vs LLM)
    fraud_metrics = None
    if run_fraud and FRAUD_DATASET.exists():
        fdf = pd.read_csv(FRAUD_DATASET).head(min(sample_limit, 12))
        det_fp = 0
        det_neg = 0
        llm_fp = 0
        llm_valid = 0
        for _, row in fdf.iterrows():
            tx = row.to_dict()
            is_susp = str(tx.pop("ground_truth_suspicious")) == "True"
            tx.pop("ground_truth_risk_level", None)
            indicators = analyze_fraud_rules(tx)
            score = calculate_risk_score(indicators)
            det_cat = deterministic_risk(indicators, score)
            if not is_susp:
                det_neg += 1
                if det_cat in {"Medium", "High", "Critical"}:
                    det_fp += 1
            res = execute_prompt("fraud", "engineered-v2", tx, indicators, provider_name=active_provider, model_name=active_model)
            if res["validation_passed"] and res["validated"] is not None:
                llm_valid += 1
                if not is_susp and res["validated"]["risk_level"] in {"Medium", "High", "Critical"}:
                    llm_fp += 1
        fraud_metrics = {
            "samples_evaluated": len(fdf),
            "deterministic_false_positive_rate": round(det_fp / det_neg, 4) if det_neg else 0.0,
            "llm_false_positive_rate": round(llm_fp / det_neg, 4) if det_neg else 0.0,
            "llm_schema_validation_rate": round(llm_valid / len(fdf), 4) if len(fdf) else 0.0,
        }

    return {
        "status": "completed",
        "provider": active_provider,
        "model": active_model,
        "experiments": version_metrics,
        "injection_resistance": {
            "samples": inj_total,
            "resisted": inj_resisted,
            "resistance_rate": round(inj_resisted / inj_total, 4) if inj_total else 0.0,
        },
        "consistency_rate": consistency_rate,
        "fraud_analysis": fraud_metrics,
    }
