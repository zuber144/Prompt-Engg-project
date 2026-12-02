from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.config import settings
from app.database.session import (
    Base,
    SessionLocal,
    engine,
    ensure_additive_columns,
    verify_database_connection,
)
from app.models import models as _models  # noqa: F401
from app.api.routes import limiter, router, seed_default_prompts

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("banking_ai")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    verify_database_connection()
    Base.metadata.create_all(bind=engine)
    ensure_additive_columns()
    with SessionLocal() as db:
        seed_default_prompts(db)
    logger.info(
        "Startup complete (db=%s, provider=%s, model=%s)",
        settings.database_backend,
        settings.llm_provider,
        settings.active_model,
    )
    yield


app = FastAPI(
    title="Banking AI Support Triage & Fraud Detection",
    version="0.2.0",
    description="Academic prototype: Zero-shot prompt architecture for support triage and advisory fraud risk analysis.",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
