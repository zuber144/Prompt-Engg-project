from datetime import datetime, timezone


INDICATOR_WEIGHTS = {
    "Transaction amount is at least 5x the previous transaction": 35,
    "Transaction amount deviates significantly (>=3x) from customer average": 25,
    "Transaction amount is substantially below the previous transaction": 15,
    "Configured high-value threshold exceeded (50,000 units)": 25,
    "Location changed within 30 minutes": 30,
    "Transaction location differs from the previous location": 15,
    "Very short time interval since the previous transaction": 20,
    "High transaction velocity (3+ transactions in recent history)": 25,
    "High-risk or unusual transaction channel for amount": 15,
    "Unseen merchant compared to customer transaction history": 10,
}


def analyze_fraud_rules(data: dict, history: list[dict] | None = None) -> list[str]:
    """Compute deterministic Python fraud risk indicators from transaction and customer history."""
    indicators: list[str] = []
    amount = float(data["amount"])
    previous = data.get("previous_amount")
    previous_location = data.get("previous_location")
    location = str(data["location"])
    merchant = str(data.get("merchant", ""))
    channel = str(data.get("channel") or "").lower()
    minutes = data.get("time_difference_minutes")

    if history:
        if previous is None and len(history) > 0:
            previous = float(history[0]["amount"])
        if not previous_location and len(history) > 0:
            previous_location = str(history[0]["location"])
        avg_amount = sum(float(h["amount"]) for h in history) / len(history)
        if avg_amount > 0 and amount >= avg_amount * 3:
            indicators.append("Transaction amount deviates significantly (>=3x) from customer average")
        seen_merchants = {str(h["merchant"]).lower() for h in history if h.get("merchant")}
        if seen_merchants and merchant.lower() not in seen_merchants:
            indicators.append("Unseen merchant compared to customer transaction history")
        if len(history) >= 3:
            indicators.append("High transaction velocity (3+ transactions in recent history)")

    if previous is not None:
        if previous > 0 and amount >= previous * 5:
            indicators.append("Transaction amount is at least 5x the previous transaction")
        if previous > 0 and amount <= previous * 0.02:
            indicators.append("Transaction amount is substantially below the previous transaction")

    if previous_location and location.lower() != previous_location.lower():
        if minutes is not None and minutes <= 30:
            indicators.append("Location changed within 30 minutes")
        elif minutes is not None:
            indicators.append("Transaction location differs from the previous location")

    if minutes is not None and minutes <= 10:
        indicators.append("Very short time interval since the previous transaction")
    if amount >= 50000:
        indicators.append("Configured high-value threshold exceeded (50,000 units)")
    if channel in {"crypto", "international wire", "wire"} and amount >= 10000:
        indicators.append("High-risk or unusual transaction channel for amount")

    return indicators


def calculate_risk_score(indicators: list[str]) -> int:
    """Calculate a deterministic numerical risk score from 0 to 100."""
    score = sum(INDICATOR_WEIGHTS.get(ind, 15) for ind in indicators)
    return min(score, 100)


def deterministic_risk(indicators: list[str], score: int | None = None) -> str:
    """Map indicators and score to Low, Medium, High, or Critical risk category."""
    if any("amount" in item.lower() and "5x" in item.lower() for item in indicators):
        return "Critical"
    computed = score if score is not None else calculate_risk_score(indicators)
    if computed >= 75 or len(indicators) >= 3:
        return "High"
    if computed >= 25 or len(indicators) >= 1:
        return "Medium"
    return "Low"


def parse_timestamp(ts: str) -> datetime | None:
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)
