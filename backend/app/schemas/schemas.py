from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class ComplaintCategory(str, Enum):
    UNAUTHORIZED_TRANSACTION = "Unauthorized Transaction"
    CARD_ISSUES = "Card Issues"
    ACCOUNT_ACCESS = "Account Access"
    FAILED_TRANSACTION = "Failed Transaction"
    DUPLICATE_TRANSACTION = "Duplicate Transaction"
    LOAN_EMI = "Loan and EMI"
    ACCOUNT_MANAGEMENT = "Account Management"
    PAYMENT_ISSUES = "Payment Issues"
    TECHNICAL_SUPPORT = "Technical Support"
    GENERAL_INQUIRY = "General Inquiry"


class Priority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class Urgency(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    IMMEDIATE = "Immediate"


class Sentiment(str, Enum):
    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    NEGATIVE = "Negative"


class TriageOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: ComplaintCategory
    intent: str = Field(max_length=120)
    priority: Priority
    urgency: Urgency
    sentiment: Sentiment
    recommended_department: str = Field(max_length=120)
    suggested_next_action: str = Field(max_length=500)
    missing_information: list[str] = Field(default_factory=list, max_length=10)
    explanation: str = Field(max_length=1000)
    human_escalation: bool


class ComplaintInput(BaseModel):
    text: str = Field(min_length=3, max_length=4000)
    customer_name: str | None = Field(default=None, max_length=120)
    customer_reference: str | None = Field(default=None, max_length=64)
    prompt_version: str | None = Field(default=None, max_length=64)
    provider: str | None = Field(default=None, pattern="^(groq|ollama)$")


class TransactionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    transaction_id: str = Field(min_length=1, max_length=64)
    customer_id: str = Field(min_length=1, max_length=64)
    amount: float = Field(gt=0, le=100_000_000)
    timestamp: str
    location: str = Field(min_length=1, max_length=120)
    merchant: str = Field(min_length=1, max_length=120)
    transaction_type: str = Field(min_length=1, max_length=64)
    previous_amount: float | None = Field(default=None, ge=0)
    previous_location: str | None = None
    time_difference_minutes: float | None = Field(default=None, ge=0)
    channel: str | None = Field(default=None, max_length=64)
    provider: str | None = Field(default=None, pattern="^(groq|ollama)$")


class FraudOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    risk_level: str = Field(pattern="^(Low|Medium|High|Critical)$")
    identified_risk_indicators: list[str] = Field(max_length=20)
    explanation: str = Field(max_length=1000)
    supporting_transaction_evidence: list[str] = Field(max_length=20)
    missing_information: list[str] = Field(default_factory=list, max_length=10)
    recommended_investigation_action: str = Field(max_length=500)
    human_review_required: bool


class PromptExecute(BaseModel):
    version: str = Field(default="engineered-v2")
    task: str = Field(pattern="^(triage|fraud)$")
    input_data: dict
    provider: str | None = Field(default=None, pattern="^(groq|ollama)$")
    model: str | None = Field(default=None, max_length=120)


class PromptCompareRequest(BaseModel):
    task: str = Field(pattern="^(triage|fraud)$")
    input_data: dict
    versions: list[str] = Field(default=["basic-v1", "engineered-v2"], min_length=2, max_length=4)
    provider: str | None = Field(default=None, pattern="^(groq|ollama)$")
    model: str | None = Field(default=None, max_length=120)


class PromptVersionCreate(BaseModel):
    template_name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=500)
    task: str = Field(pattern="^(triage|fraud)$")
    version: str = Field(min_length=2, max_length=32)
    content: str = Field(min_length=10, max_length=10000)
    is_active: bool = False


class ReviewInput(BaseModel):
    complaint_id: int | None = None
    fraud_alert_id: int | None = None
    decision: str = Field(pattern="^(approved|rejected|escalated|corrected)$")
    corrected_classification: str | None = Field(default=None, max_length=64)
    comments: str | None = Field(default=None, max_length=2000)
    reviewer: str = Field(default="Analyst", max_length=120)


class EvaluationRunRequest(BaseModel):
    name: str = Field(default="Zero-Shot Prompt Evaluation", max_length=120)
    sample_limit: int = Field(default=20, ge=1, le=200)
    versions: list[str] = Field(default=["basic-v1", "engineered-v2"], min_length=1, max_length=4)
    provider: str | None = Field(default=None, pattern="^(groq|ollama)$")
    model: str | None = Field(default=None, max_length=120)
    run_consistency: bool = True
    run_fraud: bool = True
