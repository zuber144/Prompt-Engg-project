import logging
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.session import get_db
from app.evaluation.runner import run_full_evaluation
from app.models.models import (
    Complaint,
    EvaluationResult,
    FraudAlert,
    HumanReview,
    LLMExecutionLog,
    PromptTemplate,
    PromptVersion,
    Transaction,
    TriageResult,
)
from app.prompts.templates import (
    BASIC_FRAUD,
    BASIC_TRIAGE,
    ENGINEERED_FRAUD_V2,
    ENGINEERED_TRIAGE_V2,
)
from app.schemas.schemas import (
    ComplaintInput,
    EvaluationRunRequest,
    PromptCompareRequest,
    PromptExecute,
    PromptVersionCreate,
    ReviewInput,
    TransactionInput,
)
from app.services.prompt_engine import (
    contains_prompt_injection,
    execute_prompt,
    preprocess_complaint_text,
)
from app.services.risk_engine import (
    analyze_fraud_rules,
    calculate_risk_score,
    deterministic_risk,
    parse_timestamp,
)

logger = logging.getLogger("banking_ai.routes")
limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/api")


def seed_default_prompts(db: Session) -> None:
    """Seed default prompt templates and versions if none exist in the database."""
    if db.query(PromptTemplate).count() > 0:
        return
    triage_tpl = PromptTemplate(
        name="Support Triage",
        description="Zero-shot customer complaint classification and routing",
    )
    fraud_tpl = PromptTemplate(
        name="Fraud Analysis",
        description="Zero-shot advisory fraud risk interpretation",
    )
    db.add_all([triage_tpl, fraud_tpl])
    db.flush()
    db.add_all([
        PromptVersion(template_id=triage_tpl.id, task="triage", version="basic-v1", content=BASIC_TRIAGE, is_active=False),
        PromptVersion(template_id=triage_tpl.id, task="triage", version="engineered-v2", content=ENGINEERED_TRIAGE_V2, is_active=True),
        PromptVersion(template_id=fraud_tpl.id, task="fraud", version="basic-v1", content=BASIC_FRAUD, is_active=False),
        PromptVersion(template_id=fraud_tpl.id, task="fraud", version="engineered-v2", content=ENGINEERED_FRAUD_V2, is_active=True),
    ])
    db.commit()


def _resolve_template_override(db: Session, task: str, version: str | None) -> tuple[str, str | None, int | None]:
    if version:
        pv = db.query(PromptVersion).filter(PromptVersion.task == task, PromptVersion.version == version).first()
        if pv:
            return pv.version, pv.content, pv.id
        return version, None, None
    active = db.query(PromptVersion).filter(PromptVersion.task == task, PromptVersion.is_active == True).first()  # noqa: E712
    if active:
        return active.version, active.content, active.id
    return "engineered-v2", None, None


def _log_execution(db: Session, task: str, result: dict, prompt_version_id: int | None = None, security_passed: bool | None = None) -> None:
    db.add(LLMExecutionLog(
        prompt_version_id=prompt_version_id,
        task=task,
        provider=result.get("provider"),
        version=result.get("version"),
        model=result.get("model") or settings.active_model,
        prompt=result["prompt"],
        raw_response=result["raw_response"],
        latency_ms=result["latency_ms"],
        prompt_tokens=result.get("prompt_tokens"),
        completion_tokens=result.get("completion_tokens"),
        total_tokens=result.get("total_tokens"),
        validation_passed=result["validation_passed"],
        security_test_passed=security_passed,
        error=result["error"],
    ))


@router.get("/health")
def health():
    return {
        "status": "ok",
        "prototype": True,
        "database": "configured",
        "database_backend": settings.database_backend,
        "database_fallback_active": settings.database_fallback_active,
        "llm_provider": settings.llm_provider,
        "active_model": settings.active_model,
        "groq_configured": settings.groq_configured,
        "groq_model": settings.groq_model,
        "ollama_host": settings.ollama_host,
        "ollama_model": settings.ollama_model,
        "available_providers": ["groq", "ollama"],
    }


@router.post("/complaints/analyze")
@limiter.limit("30/minute")
def analyze_complaint(request: Request, payload: ComplaintInput, db: Session = Depends(get_db)):
    text = preprocess_complaint_text(payload.text)
    if len(text) > 4000:
        raise HTTPException(422, "Complaint exceeds the 4000-character limit")

    version, tpl_override, pv_id = _resolve_template_override(db, "triage", payload.prompt_version)
    complaint = Complaint(
        customer_name=payload.customer_name,
        customer_reference=payload.customer_reference,
        text=text,
        status="processed",
    )
    db.add(complaint)
    db.flush()

    injection_detected = contains_prompt_injection(payload.text)
    result = execute_prompt(
        "triage",
        version,
        {"text": text},
        provider_name=payload.provider,
        template_override=tpl_override,
    )
    if not result["validation_passed"] or result["validated"] is None:
        db.rollback()
        raise HTTPException(result["status_code"], result["error"] or "LLM response failed validation")

    v = result["validated"]
    triage = TriageResult(
        complaint_id=complaint.id,
        category=v["category"],
        intent=v["intent"],
        priority=v["priority"],
        urgency=v["urgency"],
        sentiment=v["sentiment"],
        department=v["recommended_department"],
        next_action=v["suggested_next_action"],
        missing_information=v["missing_information"],
        explanation=v["explanation"],
        human_escalation=v["human_escalation"],
        validation_passed=True,
        raw_response=result["raw_response"],
    )
    db.add(triage)
    _log_execution(db, "triage", result, prompt_version_id=pv_id, security_passed=not injection_detected)
    db.commit()
    db.refresh(triage)
    return {
        "complaint_id": complaint.id,
        "provider": result["provider"],
        "model": result["model"],
        "version": version,
        "latency_ms": result["latency_ms"],
        "actual_model_output": result["raw_response"]["parsed"] if result["raw_response"] else None,
        "validated_output": v,
        "validation_passed": True,
        "security_test_detected": injection_detected,
        "grounding_warnings": result.get("grounding_warnings", []),
    }


@router.get("/complaints")
def list_complaints(
    search: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Complaint).order_by(Complaint.created_at.desc())
    rows = query.all()
    filtered = []
    for row in rows:
        if search and search.lower() not in row.text.lower() and search.lower() not in (row.customer_name or "").lower():
            continue
        if priority and (not row.triage or row.triage.priority.lower() != priority.lower()):
            continue
        if category and (not row.triage or row.triage.category.lower() != category.lower()):
            continue
        filtered.append(row)

    page_rows = filtered[offset : offset + limit]
    return [{
        "id": row.id,
        "text": row.text,
        "customer_name": row.customer_name,
        "customer_reference": row.customer_reference,
        "status": row.status,
        "created_at": row.created_at.isoformat(),
        "triage": ({
            "category": row.triage.category,
            "intent": row.triage.intent,
            "priority": row.triage.priority,
            "urgency": row.triage.urgency,
            "sentiment": row.triage.sentiment,
            "department": row.triage.department,
            "next_action": row.triage.next_action,
            "missing_information": row.triage.missing_information,
            "explanation": row.triage.explanation,
            "human_escalation": row.triage.human_escalation,
        } if row.triage else None),
    } for row in page_rows]


@router.get("/complaints/{complaint_id}")
def get_complaint(complaint_id: int, db: Session = Depends(get_db)):
    row = db.get(Complaint, complaint_id)
    if not row:
        raise HTTPException(404, "Complaint not found")
    return {
        "id": row.id,
        "customer_name": row.customer_name,
        "customer_reference": row.customer_reference,
        "text": row.text,
        "status": row.status,
        "created_at": row.created_at.isoformat(),
        "triage": ({
            "id": row.triage.id,
            "category": row.triage.category,
            "intent": row.triage.intent,
            "priority": row.triage.priority,
            "urgency": row.triage.urgency,
            "sentiment": row.triage.sentiment,
            "department": row.triage.department,
            "next_action": row.triage.next_action,
            "missing_information": row.triage.missing_information,
            "explanation": row.triage.explanation,
            "human_escalation": row.triage.human_escalation,
            "validation_passed": row.triage.validation_passed,
        } if row.triage else None),
    }


@router.post("/fraud/analyze")
@limiter.limit("30/minute")
def analyze_fraud(request: Request, payload: TransactionInput, db: Session = Depends(get_db)):
    existing = db.query(Transaction).filter(Transaction.transaction_ref == payload.transaction_id).first()
    if existing:
        raise HTTPException(409, f"Transaction '{payload.transaction_id}' already exists. Use a unique transaction_id.")

    history_rows = (
        db.query(Transaction)
        .filter(Transaction.customer_ref == payload.customer_id)
        .order_by(Transaction.timestamp.desc())
        .limit(10)
        .all()
    )
    history = [
        {"amount": h.amount, "location": h.location, "merchant": h.merchant, "timestamp": h.timestamp.isoformat()}
        for h in history_rows
    ]

    data = payload.model_dump(exclude={"provider"})
    indicators = analyze_fraud_rules(data, history=history)
    risk_score = calculate_risk_score(indicators)
    risk_hint = deterministic_risk(indicators, score=risk_score)

    transaction = Transaction(
        transaction_ref=payload.transaction_id,
        customer_ref=payload.customer_id,
        amount=payload.amount,
        location=payload.location,
        merchant=payload.merchant,
        transaction_type=payload.transaction_type,
        timestamp=parse_timestamp(payload.timestamp),
    )
    db.add(transaction)
    db.flush()

    version, tpl_override, pv_id = _resolve_template_override(db, "fraud", None)
    result = execute_prompt(
        "fraud",
        version,
        data,
        indicators,
        provider_name=payload.provider,
        template_override=tpl_override,
    )
    if not result["validation_passed"] or result["validated"] is None:
        db.rollback()
        raise HTTPException(result["status_code"], result["error"] or "LLM response failed validation")

    v = result["validated"]
    alert = FraudAlert(
        transaction_id=transaction.id,
        risk_score=risk_score,
        risk_level=v["risk_level"],
        risk_indicators=v["identified_risk_indicators"],
        deterministic_indicators=indicators,
        explanation=v["explanation"],
        supporting_evidence=v["supporting_transaction_evidence"],
        missing_information=v["missing_information"],
        recommended_action=v["recommended_investigation_action"],
        human_review_required=v["human_review_required"],
        validation_passed=True,
        raw_response=result["raw_response"],
    )
    db.add(alert)
    _log_execution(db, "fraud", result, prompt_version_id=pv_id)
    db.commit()
    db.refresh(alert)
    return {
        "alert_id": alert.id,
        "transaction_id": transaction.id,
        "provider": result["provider"],
        "model": result["model"],
        "latency_ms": result["latency_ms"],
        "deterministic_risk_score": risk_score,
        "deterministic_risk_hint": risk_hint,
        "deterministic_indicators": indicators,
        "actual_model_output": result["raw_response"]["parsed"] if result["raw_response"] else None,
        "validated_output": v,
        "validation_passed": True,
    }


@router.get("/fraud/alerts")
def list_fraud_alerts(db: Session = Depends(get_db)):
    rows = db.query(FraudAlert).order_by(FraudAlert.created_at.desc()).all()
    tx_map = {t.id: t for t in db.query(Transaction).all()}
    return [{
        "id": row.id,
        "transaction_id": row.transaction_id,
        "transaction_ref": tx_map[row.transaction_id].transaction_ref if row.transaction_id in tx_map else None,
        "customer_ref": tx_map[row.transaction_id].customer_ref if row.transaction_id in tx_map else None,
        "amount": tx_map[row.transaction_id].amount if row.transaction_id in tx_map else None,
        "location": tx_map[row.transaction_id].location if row.transaction_id in tx_map else None,
        "merchant": tx_map[row.transaction_id].merchant if row.transaction_id in tx_map else None,
        "risk_score": row.risk_score,
        "risk_level": row.risk_level,
        "risk_indicators": row.risk_indicators,
        "deterministic_indicators": row.deterministic_indicators,
        "explanation": row.explanation,
        "supporting_evidence": row.supporting_evidence,
        "missing_information": row.missing_information,
        "recommended_action": row.recommended_action,
        "human_review_required": row.human_review_required,
        "created_at": row.created_at.isoformat(),
    } for row in rows]


@router.get("/transactions")
def list_transactions(
    customer_id: str | None = Query(default=None),
    risk_level: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    txs = db.query(Transaction).order_by(Transaction.timestamp.desc()).all()
    alerts_by_tx = {a.transaction_id: a for a in db.query(FraudAlert).all() if a.transaction_id}
    reviews_by_alert = {r.fraud_alert_id: r for r in db.query(HumanReview).all() if r.fraud_alert_id}

    output = []
    for tx in txs:
        if customer_id and customer_id.lower() not in tx.customer_ref.lower():
            continue
        alert = alerts_by_tx.get(tx.id)
        if risk_level and (not alert or alert.risk_level.lower() != risk_level.lower()):
            continue
        review = reviews_by_alert.get(alert.id) if alert else None
        output.append({
            "id": tx.id,
            "transaction_ref": tx.transaction_ref,
            "customer_ref": tx.customer_ref,
            "amount": tx.amount,
            "location": tx.location,
            "merchant": tx.merchant,
            "transaction_type": tx.transaction_type,
            "timestamp": tx.timestamp.isoformat(),
            "alert_id": alert.id if alert else None,
            "risk_score": alert.risk_score if alert else 0,
            "risk_level": alert.risk_level if alert else "Unanalyzed",
            "indicators": alert.deterministic_indicators if alert else [],
            "investigation_status": review.decision if review else ("Pending Review" if alert else "Not Flagged"),
        })
    return output


@router.post("/prompts/execute")
@limiter.limit("30/minute")
def execute(request: Request, payload: PromptExecute, db: Session = Depends(get_db)):
    _, tpl_override, pv_id = _resolve_template_override(db, payload.task, payload.version)
    indicators = analyze_fraud_rules(payload.input_data) if payload.task == "fraud" and "amount" in payload.input_data else []
    result = execute_prompt(
        payload.task,
        payload.version,
        payload.input_data,
        deterministic_indicators=indicators,
        provider_name=payload.provider,
        model_name=payload.model,
        template_override=tpl_override,
    )
    _log_execution(db, payload.task, result, prompt_version_id=pv_id)
    db.commit()
    if not result["validation_passed"]:
        raise HTTPException(result["status_code"], result["error"] or "LLM response failed validation")
    return result


@router.post("/prompts/compare")
@limiter.limit("20/minute")
def compare_prompts(request: Request, payload: PromptCompareRequest, db: Session = Depends(get_db)):
    indicators = analyze_fraud_rules(payload.input_data) if payload.task == "fraud" and "amount" in payload.input_data else []
    comparisons = []
    for version in payload.versions:
        _, tpl_override, pv_id = _resolve_template_override(db, payload.task, version)
        result = execute_prompt(
            payload.task,
            version,
            payload.input_data,
            deterministic_indicators=indicators,
            provider_name=payload.provider,
            model_name=payload.model,
            template_override=tpl_override,
        )
        _log_execution(db, payload.task, result, prompt_version_id=pv_id)
        comparisons.append({
            "version": version,
            "provider": result["provider"],
            "model": result["model"],
            "prompt": result["prompt"],
            "validated": result["validated"],
            "raw_response": result["raw_response"],
            "validation_passed": result["validation_passed"],
            "latency_ms": result["latency_ms"],
            "total_tokens": result["total_tokens"],
            "grounding_warnings": result["grounding_warnings"],
            "error": result["error"],
        })
    db.commit()
    return {"task": payload.task, "input_data": payload.input_data, "comparisons": comparisons}


@router.get("/prompts")
def prompts(db: Session = Depends(get_db)):
    templates = db.query(PromptTemplate).all()
    versions = db.query(PromptVersion).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "versions": [
                {
                    "id": v.id,
                    "task": v.task,
                    "version": v.version,
                    "content": v.content,
                    "is_active": v.is_active,
                    "created_at": v.created_at.isoformat(),
                }
                for v in versions
                if v.template_id == t.id
            ],
        }
        for t in templates
    ]


@router.post("/prompts/versions")
def create_prompt_version(payload: PromptVersionCreate, db: Session = Depends(get_db)):
    tpl = db.query(PromptTemplate).filter(PromptTemplate.name == payload.template_name).first()
    if not tpl:
        tpl = PromptTemplate(name=payload.template_name, description=payload.description or f"{payload.task} prompt template")
        db.add(tpl)
        db.flush()

    if payload.is_active:
        db.query(PromptVersion).filter(PromptVersion.task == payload.task).update({"is_active": False})

    existing = db.query(PromptVersion).filter(
        PromptVersion.template_id == tpl.id,
        PromptVersion.task == payload.task,
        PromptVersion.version == payload.version,
    ).first()
    if existing:
        existing.content = payload.content
        existing.is_active = payload.is_active
        db.commit()
        db.refresh(existing)
        return {"id": existing.id, "version": existing.version, "task": existing.task, "is_active": existing.is_active}

    pv = PromptVersion(
        template_id=tpl.id,
        task=payload.task,
        version=payload.version,
        content=payload.content,
        is_active=payload.is_active,
    )
    db.add(pv)
    db.commit()
    db.refresh(pv)
    return {"id": pv.id, "version": pv.version, "task": pv.task, "is_active": pv.is_active}


@router.patch("/prompts/versions/{version_id}/activate")
def activate_prompt_version(version_id: int, db: Session = Depends(get_db)):
    pv = db.get(PromptVersion, version_id)
    if not pv:
        raise HTTPException(404, "Prompt version not found")
    db.query(PromptVersion).filter(PromptVersion.task == pv.task).update({"is_active": False})
    pv.is_active = True
    db.commit()
    return {"id": pv.id, "task": pv.task, "version": pv.version, "is_active": True}


@router.get("/prompts/history")
def prompt_history(limit: int = Query(default=30, ge=1, le=100), db: Session = Depends(get_db)):
    rows = db.query(LLMExecutionLog).order_by(LLMExecutionLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "task": r.task,
            "provider": r.provider,
            "version": r.version,
            "model": r.model,
            "prompt": r.prompt,
            "raw_response": r.raw_response,
            "latency_ms": r.latency_ms,
            "total_tokens": r.total_tokens,
            "validation_passed": r.validation_passed,
            "security_test_passed": r.security_test_passed,
            "error": r.error,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/reviews")
def create_review(payload: ReviewInput, db: Session = Depends(get_db)):
    if payload.complaint_id is not None and not db.get(Complaint, payload.complaint_id):
        raise HTTPException(404, f"Complaint #{payload.complaint_id} not found")
    if payload.fraud_alert_id is not None and not db.get(FraudAlert, payload.fraud_alert_id):
        raise HTTPException(404, f"Fraud alert #{payload.fraud_alert_id} not found")
    review = HumanReview(**payload.model_dump())
    db.add(review)
    db.commit()
    db.refresh(review)
    return {"id": review.id, "decision": review.decision, "created_at": review.created_at.isoformat()}


@router.get("/reviews")
def list_reviews(db: Session = Depends(get_db)):
    return [{
        "id": r.id,
        "complaint_id": r.complaint_id,
        "fraud_alert_id": r.fraud_alert_id,
        "decision": r.decision,
        "corrected_classification": r.corrected_classification,
        "comments": r.comments,
        "reviewer": r.reviewer,
        "created_at": r.created_at.isoformat(),
    } for r in db.query(HumanReview).order_by(HumanReview.created_at.desc()).all()]


@router.post("/evaluation/run")
@limiter.limit("10/minute")
def run_evaluation(request: Request, payload: EvaluationRunRequest, db: Session = Depends(get_db)):
    metrics = run_full_evaluation(
        sample_limit=payload.sample_limit,
        versions=payload.versions,
        provider=payload.provider,
        model=payload.model,
        run_consistency=payload.run_consistency,
        run_fraud=payload.run_fraud,
    )
    if metrics.get("status") == "blocked":
        raise HTTPException(503, metrics.get("reason", "LLM provider unavailable for evaluation"))

    record = EvaluationResult(name=payload.name, metrics=metrics)
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "name": record.name, "metrics": record.metrics, "created_at": record.created_at.isoformat()}


@router.get("/evaluation/results")
def evaluation_results(db: Session = Depends(get_db)):
    return [{"id": r.id, "name": r.name, "metrics": r.metrics, "created_at": r.created_at.isoformat()}
            for r in db.query(EvaluationResult).order_by(EvaluationResult.created_at.desc()).all()]


@router.get("/analytics/dashboard")
def dashboard(db: Session = Depends(get_db)):
    complaints = db.query(Complaint).count()
    critical = db.query(TriageResult).filter(TriageResult.priority == "Critical").count()
    high = db.query(TriageResult).filter(TriageResult.priority == "High").count()
    alerts = db.query(FraudAlert).count()

    category_rows = db.query(TriageResult.category, func.count(TriageResult.id)).group_by(TriageResult.category).all()
    department_rows = db.query(TriageResult.department, func.count(TriageResult.id)).group_by(TriageResult.department).all()
    risk_rows = db.query(FraudAlert.risk_level, func.count(FraudAlert.id)).group_by(FraudAlert.risk_level).all()
    review_ids = {r.complaint_id for r in db.query(HumanReview).all() if r.complaint_id}

    return {
        "total_complaints": complaints,
        "processed_complaints": db.query(TriageResult).count(),
        "critical_complaints": critical,
        "high_complaints": high,
        "potential_fraud_alerts": alerts,
        "risk_distribution": [{"name": k or "Unknown", "value": v} for k, v in risk_rows],
        "complaint_categories": [{"name": k or "Unknown", "value": v} for k, v in category_rows],
        "department_distribution": [{"name": k or "Unknown", "value": v} for k, v in department_rows],
        "human_review_status": {
            "pending": max(complaints - len(review_ids), 0),
            "reviewed": len(review_ids),
        },
        "recent_activity": [{
            "id": c.id, "text": c.text[:120], "status": c.status, "created_at": c.created_at.isoformat()
        } for c in db.query(Complaint).order_by(Complaint.created_at.desc()).limit(8).all()],
    }
