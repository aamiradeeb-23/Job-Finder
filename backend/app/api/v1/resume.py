"""AI Resume Optimizer endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.schemas.resume import (
    ATSAnalyzeRequest,
    ATSAnalyzeResponse,
    CoverLetterRequest,
    CoverLetterResponse,
    ResumeOptimizeRequest,
    ResumeOptimizeResponse,
)
from app.services.resume_optimizer import ResumeOptimizerService

router = APIRouter(prefix="/resume", tags=["resume-optimizer"])


@router.post(
    "/optimize",
    response_model=ResumeOptimizeResponse,
    summary="Full AI resume optimization for a target job",
)
async def optimize_resume(
    payload: ResumeOptimizeRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> ResumeOptimizeResponse:
    service = ResumeOptimizerService(session=db)
    result = await service.optimize(
        resume_text=payload.resume_text,
        job_id=payload.job_id,
        job_title=payload.job_title,
        company=payload.company,
        job_description=payload.job_description,
        user_id=current_user.id,
        use_llm=payload.use_llm,
    )
    return ResumeOptimizeResponse.model_validate(result)


@router.post(
    "/ats-score",
    response_model=ATSAnalyzeResponse,
    summary="Deterministic ATS score, missing keywords, skill recommendations",
)
async def ats_score(
    payload: ATSAnalyzeRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> ATSAnalyzeResponse:
    service = ResumeOptimizerService(session=db)
    inputs = await service.resolve_inputs(
        resume_text=payload.resume_text,
        job_id=payload.job_id,
        job_title=payload.job_title,
        company=payload.company,
        job_description=payload.job_description,
        user_id=current_user.id,
    )
    base = service.analyze_deterministic(
        resume_text=inputs["resume_text"],
        job_title=inputs["job_title"],
        job_description=inputs["job_description"],
        profile_skills=inputs["profile_skills"],
    )
    return ATSAnalyzeResponse(
        job_title=inputs["job_title"],
        company=inputs["company"],
        **base,
    )


@router.post(
    "/cover-letter",
    response_model=CoverLetterResponse,
    summary="Generate a tailored cover letter",
)
async def cover_letter(
    payload: CoverLetterRequest,
    db: DbSession,
    current_user: CurrentUser,
) -> CoverLetterResponse:
    service = ResumeOptimizerService(session=db)
    result = await service.generate_cover_letter(
        resume_text=payload.resume_text,
        job_id=payload.job_id,
        job_title=payload.job_title,
        company=payload.company,
        job_description=payload.job_description,
        user_id=current_user.id,
        use_llm=payload.use_llm,
    )
    return CoverLetterResponse.model_validate(result)
