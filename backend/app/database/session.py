from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import settings


class Base(DeclarativeBase):
    pass


def build_engine(database_url: str | None = None):
    url = database_url or settings.effective_database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, pool_pre_ping=True, connect_args=connect_args)


engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def verify_database_connection() -> None:
    """Verify database connectivity at startup with a clear error for PostgreSQL failures."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        if settings.database_backend == "postgresql":
            raise RuntimeError(
                "PostgreSQL is configured in DATABASE_URL but could not be reached. "
                "Verify the PostgreSQL service is running, the 'banking_ai' database exists, "
                "and credentials in .env are valid."
            ) from exc
        raise


def ensure_additive_columns() -> None:
    """Safely add new columns to existing tables without dropping data."""
    additive = [
        ("fraud_alerts", "risk_score", "INTEGER DEFAULT 0"),
        ("prompt_versions", "task", "VARCHAR(32) DEFAULT 'triage'"),
        ("prompt_versions", "is_active", "BOOLEAN DEFAULT 0"),
        ("llm_execution_logs", "provider", "VARCHAR(32)"),
        ("llm_execution_logs", "version", "VARCHAR(64)"),
        ("llm_execution_logs", "prompt_tokens", "INTEGER"),
        ("llm_execution_logs", "completion_tokens", "INTEGER"),
        ("llm_execution_logs", "total_tokens", "INTEGER"),
    ]
    with engine.begin() as conn:
        for table, column, col_type in additive:
            try:
                if settings.database_backend == "sqlite":
                    cols = {
                        row[1]
                        for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
                    }
                    if cols and column not in cols:
                        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"))
                else:
                    pg_type = col_type.replace("BOOLEAN DEFAULT 0", "BOOLEAN DEFAULT FALSE")
                    conn.execute(
                        text(f"ALTER TABLE IF EXISTS {table} ADD COLUMN IF NOT EXISTS {column} {pg_type}")
                    )
            except SQLAlchemyError:
                pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
