from types import SimpleNamespace
import httpx
import pytest
from app.core.config import settings
from app.services.llm_provider import GroqProvider, LLMProviderError, OllamaProvider, get_llm_provider


def test_get_llm_provider_factory():
    assert isinstance(get_llm_provider("groq"), GroqProvider)
    assert isinstance(get_llm_provider("ollama"), OllamaProvider)
    with pytest.raises(LLMProviderError) as exc:
        get_llm_provider("unknown")
    assert exc.value.status_code == 400


def test_groq_provider_requires_key(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "CHANGE_ME")
    with pytest.raises(LLMProviderError) as exc:
        GroqProvider().generate_json("sys", "user")
    assert exc.value.status_code == 503


def test_groq_provider_mocked_success(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "gsk_test_mock_key")

    class FakeCompletions:
        def create(self, **_kwargs):
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'))],
                usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15),
            )

    class FakeGroq:
        def __init__(self, **_kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr("app.services.llm_provider.groq.Groq", FakeGroq)
    resp = GroqProvider().generate_json("sys", "user")
    assert resp.provider == "groq"
    assert resp.content == '{"ok": true}'
    assert resp.total_tokens == 15


def test_ollama_provider_mocked_success_and_connection_error(monkeypatch):
    class FakeOllamaOk:
        def __init__(self, **_kwargs):
            pass

        def chat(self, **_kwargs):
            return {"message": {"content": '{"risk_level": "Low"}'}, "prompt_eval_count": 8, "eval_count": 4}

    monkeypatch.setattr("app.services.llm_provider.ollama.Client", FakeOllamaOk)
    resp = OllamaProvider().generate_json("sys", "user")
    assert resp.provider == "ollama"
    assert resp.total_tokens == 12

    class FakeOllamaFail:
        def __init__(self, **_kwargs):
            pass

        def chat(self, **_kwargs):
            raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr("app.services.llm_provider.ollama.Client", FakeOllamaFail)
    monkeypatch.setattr(settings, "llm_max_retries", 0)
    with pytest.raises(LLMProviderError) as exc:
        OllamaProvider().generate_json("sys", "user")
    assert exc.value.status_code == 503
