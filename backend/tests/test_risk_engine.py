from app.services.risk_engine import analyze_fraud_rules, calculate_risk_score, deterministic_risk


def test_location_change_and_short_interval():
    indicators = analyze_fraud_rules({
        "amount": 100,
        "previous_amount": 100,
        "previous_location": "Mumbai",
        "location": "London",
        "time_difference_minutes": 20,
    })
    assert "Location changed within 30 minutes" in indicators


def test_large_amount_relative_to_history():
    indicators = analyze_fraud_rules({
        "amount": 5000,
        "previous_amount": 100,
        "previous_location": "Mumbai",
        "location": "Mumbai",
        "time_difference_minutes": 120,
    })
    assert deterministic_risk(indicators) == "Critical"


def test_customer_history_velocity_and_risk_score():
    history = [
        {"amount": 100, "location": "Mumbai", "merchant": "FreshMart"},
        {"amount": 120, "location": "Mumbai", "merchant": "Metro Fuel"},
        {"amount": 110, "location": "Mumbai", "merchant": "City Cafe"},
    ]
    indicators = analyze_fraud_rules(
        {
            "amount": 55000,
            "location": "London",
            "merchant": "Luxury Watch",
            "channel": "Online",
            "time_difference_minutes": 5,
        },
        history=history,
    )
    score = calculate_risk_score(indicators)
    assert 0 <= score <= 100
    assert score >= 75
    assert "High transaction velocity (3+ transactions in recent history)" in indicators
    assert "Unseen merchant compared to customer transaction history" in indicators
