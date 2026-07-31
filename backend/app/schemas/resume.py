"""Resume optimizer API schemas."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from app.schemas.common import APIModel


class SkillRecommendation(APIModel):
    skill: str
    reason: str
    priority: Literal["high", "medium", "low"] = "medium"


class ResumeOptimizeRequest(APIModel):
    resume_text: str | None = Field(
        default=None,
        description="Resume plain text. Falls back to saved profile resume when omitted.",
    )
    job_id: UUID | None = Field(default=None, description="Optimize against a stored job")
    job_title: str | None = None
    company: str | None = None
    job_description: str | None = None
    use_llm: bool = Field(
        default=True,
        description="If false, return deterministic ATS/tailoring without calling the LLM",
    )


class ResumeOptimizeResponse(APIModel):
    job_title: str
    company: str
    provider: str
    ats_score: float
    ats_breakdown: dict[str, float]
    matched_keywords: list[str]
    missing_keywords: list[str]
    skill_recommendations: list[SkillRecommendation] | list[dict[str, Any]]
    tailored_resume: str | None
    cover_letter: str | None
    improvement_tips: list[str]


class CoverLetterRequest(APIModel):
    resume_text: str | None = None
    job_id: UUID | None = None
    job_title: str | None = None
    company: str | None = None
    job_description: str | None = None
    use_llm: bool = True


class CoverLetterResponse(APIModel):
    cover_letter: str
    highlights: list[str] = Field(default_factory=list)
    provider: str


class ATSAnalyzeRequest(APIModel):
    resume_text: str | None = None
    job_id: UUID | None = None
    job_title: str | None = None
    company: str | None = None
    job_description: str | None = None


class ATSAnalyzeResponse(APIModel):
    ats_score: float
    ats_breakdown: dict[str, float]
    matched_keywords: list[str]
    missing_keywords: list[str]
    skill_recommendations: list[SkillRecommendation] | list[dict[str, Any]]
    job_title: str
    company: str
