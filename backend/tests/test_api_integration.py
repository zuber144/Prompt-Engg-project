import json
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database.session import Base, get_db
from app.main import app
from app.services.llm_provider import LLMResponse


def _make_test_client(tmp_path):
    db_file = tmp_path / "test_api.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_end_to_end_triage_fraud_compare_eval_and_reviews(tmp_path, monkeypatch):
    class MockProvider:
        def generate_json(self, system_prompt, user_content, model=None):
            if "DETERMINISTIC INDICATORS" in user_content or "transaction_id" in user_content:
                payload = {
                    "risk_level": "High",
                    "identified_risk_indicators": ["Large amount spike"],
                    "explanation": "Transaction amount and location differ from prior activity.",
                    "supporting_transaction_evidence": ["Amount 52000 in London"],
                    "missing_information": ["Device fingerprint"],
                    "recommended_investigation_action": "Escalate to fraud analyst for customer verification.",
                    "human_review_required": True,
                }
            else:
                payload = {
                    "category": "Unauthorized Transaction",
                    "intent": "Report unauthorized transfer",
                    "priority": "Critical",
                    "urgency": "Immediate",
                    "sentiment": "Negative",
                    "recommended_department": "Fraud Department",
                    "suggested_next_action": "Freeze channel pending analyst review",
                    "missing_information": ["Transaction reference"],
                    "explanation": "Customer reported unauthorized funds transfer.",
                    "human_escalation": True,
                }
            return LLMResponse(
                content=json.dumps(payload),
                provider="groq",
                model="llama-3.3-70b-versatile",
                latency_ms=42,
                prompt_tokens=50,
                completion_tokens=40,
                total_tokens=90,
            )

    monkeypatch.setattr("app.services.prompt_engine.get_llm_provider", lambda _p=None: MockProvider())

    client = _make_test_client(tmp_path)
    try:
        # 1. Health
        assert client.get("/api/health").status_code == 200

        # 2. Triage analyze & history
        t_res = client.post("/api/complaints/analyze", json={"text": "Someone transferred money without my permission."})
        assert t_res.status_code == 200
        cid = t_res.json()["complaint_id"]
        assert client.get(f"/api/complaints/{cid}").status_code == 200
        assert len(client.get("/api/complaints").json()) == 1

        # 3. Fraud analyze & duplicate 409
        tx_payload = {
            "transaction_id": "TX-INT-1",
            "customer_id": "CUST-INT-1",
            "amount": 52000,
            "timestamp": "2026-11-29T10:00:00Z",
            "location": "London",
            "merchant": "Luxury Watch Co",
            "transaction_type": "Card Purchase",
            "previous_amount": 800,
            "previous_location": "Mumbai",
            "time_difference_minutes": 20,
            "channel": "Online",
        }
        f_res = client.post("/api/fraud/analyze", json=tx_payload)
        assert f_res.status_code == 200
        aid = f_res.json()["alert_id"]
        assert f_res.json()["deterministic_risk_score"] >= 50
        assert client.post("/api/fraud/analyze", json=tx_payload).status_code == 409
        assert len(client.get("/api/transactions").json()) == 1

        # 4. Prompt compare & history
        cmp_res = client.post("/api/prompts/compare", json={"task": "triage", "input_data": {"text": "Card stolen"}})
        assert cmp_res.status_code == 200
        assert len(cmp_res.json()["comparisons"]) == 2
        assert len(client.get("/api/prompts/history").json()) >= 2

        # 5. Human review linking
        rev_res = client.post("/api/reviews", json={"complaint_id": cid, "decision": "approved", "comments": "Verified"})
        assert rev_res.status_code == 200
        rev_alert = client.post("/api/reviews", json={"fraud_alert_id": aid, "decision": "escalated", "comments": "Call customer"})
        assert rev_alert.status_code == 200
        assert client.get("/api/reviews").status_code == 200

        # 6. Evaluation run (using mocked provider)
        ev_res = client.post("/api/evaluation/run", json={"sample_limit": 2, "run_consistency": True, "run_fraud": True})
        assert ev_res.status_code == 200
        assert ev_res.json()["metrics"]["status"] == "completed"
        assert len(client.get("/api/evaluation/results").json()) == 1

        # 7. Dashboard
        dash = client.get("/api/analytics/dashboard")
        assert dash.status_code == 200
        assert dash.json()["total_complaints"] == 1
    finally:
        app.dependency_overrides.clear()
