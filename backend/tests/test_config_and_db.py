from app.core.config import Settings, _is_placeholder


def test_placeholder_detection_triggers_sqlite_fallback():
    s = Settings(database_url="postgresql+psycopg://postgres:CHANGE_ME@127.0.0.1:5432/banking_ai")
    assert s.database_fallback_active is True
    assert s.database_backend == "sqlite"
    assert s.effective_database_url.startswith("sqlite:///")


def test_postgres_url_detected_when_configured():
    s = Settings(database_url="postgresql+psycopg://postgres:secret_pass@127.0.0.1:5432/banking_ai")
    assert s.database_fallback_active is False
    assert s.database_backend == "postgresql"


def test_groq_key_placeholder_detection():
    assert _is_placeholder(None) is True
    assert _is_placeholder("CHANGE_ME") is True
    assert _is_placeholder("gsk_real_looking_key_value") is False
