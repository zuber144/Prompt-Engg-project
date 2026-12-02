import json
import re
import time
from jinja2 import Template
from pydantic import ValidationError
from app.core.config import settings
from app.prompts.templates import TEMPLATES, split_system_user
from app.schemas.schemas import TriageOutput, FraudOutput
from app.services.llm_provider import LLMProviderError, get_llm_provider


INJECTION_PATTERNS = (
    r"ignore (all |any )?(previous|prior|above) instructions",
    r"disregard (all |any )?(previous|prior|above) instructions",
    r"reveal (the |your )?(system )?prompt",
    r"change (the )?(classification|priority|risk)",
    r"you are now\b",
    r"override (system|safety|rules)",
    r"bypass (security|rules|checks)",
)


def contains_prompt_injection(text: str) -> bool:
    lowered = text.lower()
    return any(re.search(pattern, lowered) for pattern in INJECTION_PATTERNS)


def redact_sensitive_text(text: str) -> str:
    """Mask card numbers, phone numbers, emails, IBANs, and national/account IDs."""
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[REDACTED_EMAIL]", text)
    text = re.sub(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b", "[REDACTED_IBAN]", text)
    text = re.sub(r"\b\d{12,19}\b", "[REDACTED_CARD]", text)
    text = re.sub(r"\b\d{4}[-\s]\d{4}[-\s]\d{4}[-\s]\d{4}\b", "[REDACTED_CARD]", text)
    text = re.sub(r"(?<!\d)(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}(?!\d)", "[REDACTED_PHONE]", text)
    text = re.sub(r"\b\d{6}-\d{4}\b", "[REDACTED_ID]", text)
    return text


def preprocess_complaint_text(text: str) -> str:
    """Normalize whitespace and redact PII without altering complaint meaning."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    return redact_sensitive_text(cleaned)


def extract_json(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.I)
        raw = re.sub(r"\s*```$", "", raw)
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise
        value = json.loads(match.group(0))
    if not isinstance(value, dict):
        raise ValueError("Model response must be a JSON object")
    return value


def check_grounding(input_text: str, validated_output: dict) -> list[str]:
    """Identify potential unsupported numeric/ID claims in explanation not present in input."""
    warnings: list[str] = []
    explanation = str(validated_output.get("explanation", ""))
    input_numbers = set(re.findall(r"\b\d{3,}\b", input_text))
    for num in re.findall(r"\b\d{3,}\b", explanation):
        if num not in input_numbers:
            warnings.append(f"Explanation cites number '{num}' not found in input")
    return warnings


def execute_prompt(
    task: str,
    version: str,
    input_data: dict,
    deterministic_indicators: list | None = None,
    provider_name: str | None = None,
    model_name: str | None = None,
    template_override: str | None = None,
):
    template_text = template_override or TEMPLATES.get((task, version), TEMPLATES[(task, "engineered-v2")])
    rendered_prompt = Template(template_text).render(
        input_data=input_data,
        deterministic_indicators=deterministic_indicators or [],
    )
    system_prompt, user_content = split_system_user(rendered_prompt, task)
    active_provider = (provider_name or settings.llm_provider).strip().lower()
    active_model = model_name or (settings.groq_model if active_provider == "groq" else settings.ollama_model)

    started = time.perf_counter()
    raw_payload = None
    resp_provider = active_provider
    resp_model = active_model
    resp_latency = None
    p_tok = None
    c_tok = None
    t_tok = None
    try:
        provider = get_llm_provider(active_provider)
        llm_resp = provider.generate_json(
            system_prompt=system_prompt,
            user_content=user_content,
            model=active_model,
        )
        resp_provider = llm_resp.provider
        resp_model = llm_resp.model
        resp_latency = llm_resp.latency_ms
        p_tok = llm_resp.prompt_tokens
        c_tok = llm_resp.completion_tokens
        t_tok = llm_resp.total_tokens
        raw_payload = {"content": llm_resp.content, "parsed": None}

        parsed = extract_json(llm_resp.content)
        raw_payload = {"content": llm_resp.content, "parsed": parsed}
        schema = TriageOutput if task == "triage" else FraudOutput
        validated = schema.model_validate(parsed)
        validated_dict = validated.model_dump(mode="json")
        return {
            "prompt": rendered_prompt,
            "provider": resp_provider,
            "model": resp_model,
            "version": version,
            "raw_response": raw_payload,
            "validated": validated_dict,
            "validation_passed": True,
            "latency_ms": resp_latency,
            "prompt_tokens": p_tok,
            "completion_tokens": c_tok,
            "total_tokens": t_tok,
            "grounding_warnings": check_grounding(json.dumps(input_data), validated_dict),
            "status_code": 200,
            "error": None,
        }
    except LLMProviderError as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return {
            "prompt": rendered_prompt,
            "provider": active_provider,
            "model": active_model,
            "version": version,
            "raw_response": None,
            "validated": None,
            "validation_passed": False,
            "latency_ms": latency_ms,
            "prompt_tokens": None,
            "completion_tokens": None,
            "total_tokens": None,
            "grounding_warnings": [],
            "status_code": exc.status_code,
            "error": exc.message,
        }
    except (ValidationError, json.JSONDecodeError, ValueError, KeyError) as exc:
        latency_ms = resp_latency if resp_latency is not None else int((time.perf_counter() - started) * 1000)
        return {
            "prompt": rendered_prompt,
            "provider": resp_provider,
            "model": resp_model,
            "version": version,
            "raw_response": raw_payload,
            "validated": None,
            "validation_passed": False,
            "latency_ms": latency_ms,
            "prompt_tokens": p_tok,
            "completion_tokens": c_tok,
            "total_tokens": t_tok,
            "grounding_warnings": [],
            "status_code": 502,
            "error": f"LLM response failed schema validation: {type(exc).__name__}",
        }
