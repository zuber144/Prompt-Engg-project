from abc import ABC, abstractmethod
from dataclasses import dataclass
import logging
import time
import groq
import httpx
import ollama
from app.core.config import settings

logger = logging.getLogger("banking_ai.llm")


class LLMProviderError(Exception):
    """Safe, provider-agnostic error with an HTTP status code."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    latency_ms: int
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class BaseLLMProvider(ABC):
    provider_name: str

    @abstractmethod
    def generate_json(
        self,
        system_prompt: str,
        user_content: str,
        model: str | None = None,
    ) -> LLMResponse:
        raise NotImplementedError


class GroqProvider(BaseLLMProvider):
    provider_name = "groq"

    def generate_json(
        self,
        system_prompt: str,
        user_content: str,
        model: str | None = None,
    ) -> LLMResponse:
        if not settings.groq_configured:
            raise LLMProviderError(
                503,
                "Groq API key is not configured. Set GROQ_API_KEY in .env or switch LLM_PROVIDER to ollama.",
            )

        target_model = model or settings.groq_model
        client = groq.Groq(api_key=settings.groq_api_key, timeout=settings.llm_timeout)
        last_exc: Exception | None = None

        for attempt in range(settings.llm_max_retries + 1):
            started = time.perf_counter()
            try:
                response = client.chat.completions.create(
                    model=target_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ],
                    temperature=0,
                    response_format={"type": "json_object"},
                )
                latency_ms = int((time.perf_counter() - started) * 1000)
                content = response.choices[0].message.content or ""
                usage = getattr(response, "usage", None)
                return LLMResponse(
                    content=content,
                    provider=self.provider_name,
                    model=target_model,
                    latency_ms=latency_ms,
                    prompt_tokens=getattr(usage, "prompt_tokens", None) if usage else None,
                    completion_tokens=getattr(usage, "completion_tokens", None) if usage else None,
                    total_tokens=getattr(usage, "total_tokens", None) if usage else None,
                )
            except groq.AuthenticationError as exc:
                logger.warning("Groq authentication error")
                raise LLMProviderError(503, "Groq authentication failed. Verify GROQ_API_KEY in .env.") from exc
            except (groq.APIConnectionError, groq.APITimeoutError, groq.RateLimitError, httpx.HTTPError, TimeoutError) as exc:
                last_exc = exc
                logger.warning("Transient Groq error on attempt %d: %s", attempt + 1, type(exc).__name__)
                if attempt < settings.llm_max_retries:
                    time.sleep(0.5 * (2**attempt))
            except groq.APIStatusError as exc:
                last_exc = exc
                if exc.status_code >= 500 and attempt < settings.llm_max_retries:
                    logger.warning("Groq 5xx error (%s) on attempt %d", exc.status_code, attempt + 1)
                    time.sleep(0.5 * (2**attempt))
                else:
                    raise LLMProviderError(502, f"Groq API returned status {exc.status_code}.") from exc

        raise LLMProviderError(
            503,
            f"Groq provider unavailable after {settings.llm_max_retries + 1} attempts ({type(last_exc).__name__}).",
        )


class OllamaProvider(BaseLLMProvider):
    provider_name = "ollama"

    def generate_json(
        self,
        system_prompt: str,
        user_content: str,
        model: str | None = None,
    ) -> LLMResponse:
        target_model = model or settings.ollama_model
        client = ollama.Client(host=settings.ollama_host, timeout=settings.llm_timeout)
        last_exc: Exception | None = None

        for attempt in range(settings.llm_max_retries + 1):
            started = time.perf_counter()
            try:
                response = client.chat(
                    model=target_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ],
                    format="json",
                    options={"temperature": 0},
                )
                latency_ms = int((time.perf_counter() - started) * 1000)
                content = response["message"]["content"]
                p_tokens = response.get("prompt_eval_count")
                c_tokens = response.get("eval_count")
                t_tokens = (p_tokens + c_tokens) if (p_tokens is not None and c_tokens is not None) else None
                return LLMResponse(
                    content=content,
                    provider=self.provider_name,
                    model=target_model,
                    latency_ms=latency_ms,
                    prompt_tokens=p_tokens,
                    completion_tokens=c_tokens,
                    total_tokens=t_tokens,
                )
            except (httpx.HTTPError, TimeoutError, ConnectionError, OSError) as exc:
                last_exc = exc
                logger.warning("Transient Ollama error on attempt %d: %s", attempt + 1, type(exc).__name__)
                if attempt < settings.llm_max_retries:
                    time.sleep(0.5 * (2**attempt))
            except ollama.ResponseError as exc:
                raise LLMProviderError(502, f"Ollama model error: {exc.error}") from exc

        raise LLMProviderError(
            503,
            f"Ollama provider unreachable at {settings.ollama_host} ({type(last_exc).__name__}).",
        )


def get_llm_provider(provider_name: str | None = None) -> BaseLLMProvider:
    selected = (provider_name or settings.llm_provider).strip().lower()
    if selected == "groq":
        return GroqProvider()
    if selected == "ollama":
        return OllamaProvider()
    raise LLMProviderError(400, f"Unsupported LLM provider: {selected}")
