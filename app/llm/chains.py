"""LCEL chains for the tailoring pipeline.

Each builder takes a per-request chat model (constructed from the caller's session
key) and returns a runnable that emits a typed structured-output model.
"""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.runnables import Runnable

from app.llm.prompts import (
    ANALYSE_PROMPT,
    CLAIM_CHECK_PROMPT,
    CV_PARSE_PROMPT,
    GAP_PROMPT,
    LETTER_PROMPT,
    SCORE_PROMPT,
)
from app.schemas.llm_schema import (
    AnalysisResult,
    ClaimCheck,
    CoverLetterDraft,
    DimensionScores,
    GapList,
    ParsedCV,
)


def parse_chain(model: BaseChatModel) -> Runnable:
    return CV_PARSE_PROMPT | model.with_structured_output(ParsedCV)


def analyse_chain(model: BaseChatModel) -> Runnable:
    return ANALYSE_PROMPT | model.with_structured_output(AnalysisResult)


def score_chain(model: BaseChatModel) -> Runnable:
    return SCORE_PROMPT | model.with_structured_output(DimensionScores)


def gap_chain(model: BaseChatModel) -> Runnable:
    return GAP_PROMPT | model.with_structured_output(GapList)


def letter_chain(model: BaseChatModel) -> Runnable:
    return LETTER_PROMPT | model.with_structured_output(CoverLetterDraft)


def claim_check_chain(model: BaseChatModel) -> Runnable:
    return CLAIM_CHECK_PROMPT | model.with_structured_output(ClaimCheck)
