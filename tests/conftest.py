import os

os.environ.setdefault("DB_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key-0123456789")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("ANTHROPIC_API_KEY", "")
os.environ.setdefault("OPENAI_API_KEY", "")

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from langchain_core.runnables import RunnableLambda

import app.models  # noqa: F401
from app.core.session import Base
from app.core import deps
from app.main import app
from app.schemas.llm_schema import (
    AdaptedCV,
    AnalysisResult,
    ClaimCheck,
    CoverLetterDraft,
    CVChange,
    CVFlag,
    CVRole,
    DimensionScores,
    GapItem,
    GapList,
    ParsedCV,
)


# ---------------------------------------------------------------------------
# Database: file-less SQLite shared across the test session
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def db_sessionmaker():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    yield maker
    await engine.dispose()


# ---------------------------------------------------------------------------
# Fake LLM layer — canned structured outputs, no tokens spent
# ---------------------------------------------------------------------------
def _fake_parsed(_inputs):
    return ParsedCV(
        full_name="Kazeem Bello",
        headline="Data Scientist",
        summary="Full lifecycle data scientist.",
        roles=[CVRole(title="Data Scientist", organisation="Lifestalia", bullets=["Built SSIS flows"])],
        skills=["Python", "SQL", "FastAPI"],
    )


def _fake_analysis(_inputs):
    return AnalysisResult(
        adapted_cv=AdaptedCV(
            headline="Junior Data Scientist",
            summary="Full lifecycle data scientist.",
            roles=[CVRole(title="Data Scientist", organisation="Lifestalia", bullets=["Built SSIS flows"])],
            skills=["Python", "SQL"],
        ),
        changes=[CVChange(title="AI adoption promoted", rationale="Ranks first", requirement="AI fluency")],
        flags=[CVFlag(label="SQL evidence thin", severity="warn")],
    )


def _fake_scores(_inputs):
    return DimensionScores(
        experience=15, skills=15, domain=7, behavioural=13, evidence=12, keywords=12, notes="ok"
    )


def _fake_gaps(_inputs):
    return GapList(
        gaps=[
            GapItem(
                title="SQL is listed but never demonstrated",
                question="Do you have SQL work not on your CV?",
                category="skills",
                dimension="skills",
                score_impact=3,
                blocked=False,
            ),
            GapItem(
                title="No marketing or ecommerce data experience",
                question="Any ecommerce data work?",
                category="domain",
                dimension="domain",
                score_impact=4,
                blocked=True,
            ),
        ]
    )


def _fake_letter(_inputs):
    return CoverLetterDraft(body="Dear Hiring Manager,\n\nI build the full lifecycle.\n\nYours sincerely,\nKazeem Bello")


def _fake_claim_check(_inputs):
    return ClaimCheck(supported=True, unsupported_claims=[], notes="all backed")


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    monkeypatch.setattr("app.llm.provider.build_chat_model", lambda *a, **k: object())
    monkeypatch.setattr("app.services.master_cv_service.build_chat_model", lambda *a, **k: object())
    monkeypatch.setattr("app.services.analysis_service.build_chat_model", lambda *a, **k: object())
    monkeypatch.setattr("app.services.cover_letter_service.build_chat_model", lambda *a, **k: object())

    monkeypatch.setattr("app.services.master_cv_service.parse_chain", lambda m: RunnableLambda(_fake_parsed))
    monkeypatch.setattr("app.services.analysis_service.analyse_chain", lambda m: RunnableLambda(_fake_analysis))
    monkeypatch.setattr("app.services.analysis_service.score_chain", lambda m: RunnableLambda(_fake_scores))
    monkeypatch.setattr("app.services.analysis_service.gap_chain", lambda m: RunnableLambda(_fake_gaps))
    monkeypatch.setattr("app.services.cover_letter_service.letter_chain", lambda m: RunnableLambda(_fake_letter))
    monkeypatch.setattr("app.services.cover_letter_service.claim_check_chain", lambda m: RunnableLambda(_fake_claim_check))


# ---------------------------------------------------------------------------
# HTTP client with dependency overrides
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def client(db_sessionmaker):
    async def _get_session():
        async with db_sessionmaker() as session:
            yield session

    from app.schemas.llm_schema import LLMProvider

    async def _get_llm_context():
        return LLMProvider.claude, "test-key"

    app.dependency_overrides[deps.get_session] = _get_session
    app.dependency_overrides[deps.get_llm_context] = _get_llm_context

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_client(client):
    await client.post(
        "/api/v1/user/register",
        json={"full_name": "Kazeem Bello", "email": "k@example.com", "password": "Passw0rd!x"},
    )
    await client.post(
        "/api/v1/user/login",
        json={"email": "k@example.com", "password": "Passw0rd!x"},
    )
    return client
