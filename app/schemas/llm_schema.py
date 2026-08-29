from enum import Enum

from pydantic import BaseModel, Field


class LLMProvider(str, Enum):
    claude = "claude"
    openai = "openai"


# ---------------------------------------------------------------------------
# Session credential schemas (request/response for /session/llm)
# ---------------------------------------------------------------------------
class LLMCredentialIn(BaseModel):
    provider: LLMProvider
    api_key: str = Field(min_length=8)


class LLMCredentialStatus(BaseModel):
    provider: LLMProvider | None = None
    connected: bool
    source: str  # "session" | "env" | "none"


# ---------------------------------------------------------------------------
# Structured-output models used by the LangChain chains (app/llm/chains.py)
# ---------------------------------------------------------------------------
class CVRole(BaseModel):
    title: str = ""
    organisation: str = ""
    start: str = ""
    end: str = ""
    bullets: list[str] = Field(default_factory=list)


class CVProject(BaseModel):
    name: str = ""
    description: str = ""
    tech: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)


class CVEducation(BaseModel):
    qualification: str = ""
    institution: str = ""
    year: str = ""


class ParsedCV(BaseModel):
    """Structured form of the master CV, extracted once from the uploaded file."""

    full_name: str = ""
    headline: str = ""
    contact: dict[str, str] = Field(default_factory=dict)
    summary: str = ""
    roles: list[CVRole] = Field(default_factory=list)
    projects: list[CVProject] = Field(default_factory=list)
    education: list[CVEducation] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)


class AdaptedCV(BaseModel):
    """The master CV reordered / reframed against one posting. Nothing invented."""

    headline: str = ""
    summary: str = ""
    roles: list[CVRole] = Field(default_factory=list)
    projects: list[CVProject] = Field(default_factory=list)
    education: list[CVEducation] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)


class CVChange(BaseModel):
    title: str
    rationale: str
    requirement: str = Field(description="the posting requirement this edit serves")


class CVFlag(BaseModel):
    label: str
    severity: str = Field(description='one of "ok", "warn", "stop", "note"')


class AnalysisResult(BaseModel):
    adapted_cv: AdaptedCV
    changes: list[CVChange] = Field(default_factory=list)
    flags: list[CVFlag] = Field(default_factory=list)


class DimensionScores(BaseModel):
    experience: int = Field(ge=0, le=20)
    skills: int = Field(ge=0, le=20)
    domain: int = Field(ge=0, le=15)
    behavioural: int = Field(ge=0, le=15)
    evidence: int = Field(ge=0, le=15)
    keywords: int = Field(ge=0, le=15)
    notes: str = ""


class GapItem(BaseModel):
    title: str
    question: str
    category: str = ""
    dimension: str = Field(description="which scoring dimension this gap affects")
    score_impact: int = Field(default=0, ge=0, le=15)
    blocked: bool = Field(
        default=False,
        description="true when this cannot be closed on paper (interview note only)",
    )


class GapList(BaseModel):
    gaps: list[GapItem] = Field(default_factory=list)


class CoverLetterDraft(BaseModel):
    body: str


class ClaimCheck(BaseModel):
    supported: bool
    unsupported_claims: list[str] = Field(default_factory=list)
    notes: str = ""
