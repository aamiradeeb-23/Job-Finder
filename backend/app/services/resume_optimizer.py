"""AI Resume Optimizer orchestration service."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from langchain_core.language_models.chat_models import BaseChatModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.ats import recommend_skills, score_ats
from app.ai.llm import ainvoke_json, build_chat_model
from app.ai.prompts import build_cover_letter_only_prompt, build_optimizer_prompt
from app.core.config import Settings, get_settings
from app.core.exceptions import NotFoundError, ValidationAppError
from app.core.logging import get_logger
from app.repositories.job import JobRepository
from app.repositories.profile import ProfileRepository
from app.services.seed import load_profile_seed

logger = get_logger(__name__)


class ResumeOptimizerService:
    """
    Hybrid resume optimizer:
    - Deterministic ATS score + missing keywords (always available)
    - LangChain LLM for tailored resume, cover letter, refined tips
    """

    def __init__(
        self,
        session: AsyncSession | None = None,
        settings: Settings | None = None,
        llm: BaseChatModel | None = None,
    ) -> None:
        self.session = session
        self.settings = settings or get_settings()
        self._llm = llm

    @property
    def llm(self) -> BaseChatModel:
        if self._llm is None:
            self._llm = build_chat_model(self.settings)
        return self._llm

    async def resolve_inputs(
        self,
        *,
        resume_text: str | None,
        job_id: UUID | None,
        job_title: str | None,
        company: str | None,
        job_description: str | None,
        user_id: UUID | None = None,
    ) -> dict[str, Any]:
        profile_skills: list[str] = []
        resolved_resume = (resume_text or "").strip()

        if self.session is not None and user_id is not None:
            profile = await ProfileRepository(self.session).get_by_user_id(user_id)
            if profile is not None:
                profile_skills = [s.name for s in profile.skills]
                if not resolved_resume:
                    resolved_resume = (profile.resume_text or profile.summary or "").strip()

        if not profile_skills:
            seed = load_profile_seed()
            profile_skills = list(seed.get("skills", []))

        if job_id is not None:
            if self.session is None:
                raise ValidationAppError("Database session required to load job_id")
            job = await JobRepository(self.session).get_with_relations(job_id)
            if job is None:
                raise NotFoundError("Job not found")
            job_title = job.title
            company = job.company.name if job.company else (company or "Company")
            job_description = job.description
            if job.skills:
                # Prefer explicit job skills in keyword analysis by appending
                skill_blob = ", ".join(s.name for s in job.skills)
                job_description = f"{job_description}\n\nRequired skills: {skill_blob}"

        job_title = (job_title or "").strip()
        company = (company or "Hiring Company").strip()
        job_description = (job_description or "").strip()

        if not resolved_resume:
            raise ValidationAppError("resume_text is required (or save a profile resume)")
        if not job_title or not job_description:
            raise ValidationAppError("job_title and job_description are required (or pass job_id)")

        return {
            "resume_text": resolved_resume,
            "job_title": job_title,
            "company": company,
            "job_description": job_description,
            "profile_skills": profile_skills,
        }

    def analyze_deterministic(
        self,
        *,
        resume_text: str,
        job_title: str,
        job_description: str,
        profile_skills: list[str],
    ) -> dict[str, Any]:
        ats = score_ats(
            resume_text=resume_text,
            job_title=job_title,
            job_description=job_description,
            profile_skills=profile_skills,
        )
        skills = recommend_skills(
            missing_keywords=ats.missing_keywords,
            profile_skills=profile_skills,
        )
        return {
            "ats_score": ats.score,
            "ats_breakdown": ats.breakdown,
            "matched_keywords": ats.matched_keywords,
            "missing_keywords": ats.missing_keywords,
            "skill_recommendations": skills,
        }

    async def optimize(
        self,
        *,
        resume_text: str | None = None,
        job_id: UUID | None = None,
        job_title: str | None = None,
        company: str | None = None,
        job_description: str | None = None,
        user_id: UUID | None = None,
        use_llm: bool = True,
    ) -> dict[str, Any]:
        inputs = await self.resolve_inputs(
            resume_text=resume_text,
            job_id=job_id,
            job_title=job_title,
            company=company,
            job_description=job_description,
            user_id=user_id,
        )
        base = self.analyze_deterministic(
            resume_text=inputs["resume_text"],
            job_title=inputs["job_title"],
            job_description=inputs["job_description"],
            profile_skills=inputs["profile_skills"],
        )

        result: dict[str, Any] = {
            "job_title": inputs["job_title"],
            "company": inputs["company"],
            "provider": self.settings.llm_provider if use_llm else "deterministic",
            **base,
            "tailored_resume": None,
            "cover_letter": None,
            "improvement_tips": [
                f"Add missing keyword: {kw}" for kw in base["missing_keywords"][:5]
            ],
        }

        if not use_llm:
            result["tailored_resume"] = self._deterministic_tailor(
                resume_text=inputs["resume_text"],
                missing_keywords=base["missing_keywords"],
                job_title=inputs["job_title"],
            )
            result["cover_letter"] = self._deterministic_cover_letter(
                resume_text=inputs["resume_text"],
                job_title=inputs["job_title"],
                company=inputs["company"],
                missing_keywords=base["missing_keywords"],
            )
            return result

        prompt = build_optimizer_prompt(
            resume_text=inputs["resume_text"],
            job_title=inputs["job_title"],
            company=inputs["company"],
            job_description=inputs["job_description"],
            profile_skills=inputs["profile_skills"],
            missing_keywords=base["missing_keywords"],
            ats_score=base["ats_score"],
        )
        logger.info(
            "resume optimize llm provider=%s title=%s",
            self.settings.llm_provider,
            inputs["job_title"],
        )
        llm_data = await ainvoke_json(self.llm, prompt)

        # Merge: prefer LLM narrative fields; keep deterministic keywords if LLM omits
        if isinstance(llm_data.get("ats_score"), int | float):
            result["ats_score"] = round(float(llm_data["ats_score"]), 1)
        if isinstance(llm_data.get("ats_breakdown"), dict):
            result["ats_breakdown"] = {
                **result["ats_breakdown"],
                **{
                    k: float(v)
                    for k, v in llm_data["ats_breakdown"].items()
                    if isinstance(v, int | float)
                },
            }
        if isinstance(llm_data.get("missing_keywords"), list) and llm_data["missing_keywords"]:
            result["missing_keywords"] = [str(x) for x in llm_data["missing_keywords"]][:25]
        if isinstance(llm_data.get("skill_recommendations"), list) and llm_data["skill_recommendations"]:
            result["skill_recommendations"] = llm_data["skill_recommendations"]
        result["tailored_resume"] = str(llm_data.get("tailored_resume") or "").strip() or None
        result["cover_letter"] = str(llm_data.get("cover_letter") or "").strip() or None
        if isinstance(llm_data.get("improvement_tips"), list):
            result["improvement_tips"] = [str(x) for x in llm_data["improvement_tips"]][:12]
        return result

    async def generate_cover_letter(
        self,
        *,
        resume_text: str | None = None,
        job_id: UUID | None = None,
        job_title: str | None = None,
        company: str | None = None,
        job_description: str | None = None,
        user_id: UUID | None = None,
        use_llm: bool = True,
    ) -> dict[str, Any]:
        inputs = await self.resolve_inputs(
            resume_text=resume_text,
            job_id=job_id,
            job_title=job_title,
            company=company,
            job_description=job_description,
            user_id=user_id,
        )
        if not use_llm:
            base = self.analyze_deterministic(
                resume_text=inputs["resume_text"],
                job_title=inputs["job_title"],
                job_description=inputs["job_description"],
                profile_skills=inputs["profile_skills"],
            )
            return {
                "cover_letter": self._deterministic_cover_letter(
                    resume_text=inputs["resume_text"],
                    job_title=inputs["job_title"],
                    company=inputs["company"],
                    missing_keywords=base["missing_keywords"],
                ),
                "highlights": base["matched_keywords"][:5],
                "provider": "deterministic",
            }

        prompt = build_cover_letter_only_prompt(
            resume_text=inputs["resume_text"],
            job_title=inputs["job_title"],
            company=inputs["company"],
            job_description=inputs["job_description"],
        )
        data = await ainvoke_json(self.llm, prompt)
        return {
            "cover_letter": str(data.get("cover_letter") or "").strip(),
            "highlights": [str(x) for x in data.get("highlights", [])][:5],
            "provider": self.settings.llm_provider,
        }

    @staticmethod
    def _deterministic_tailor(
        *,
        resume_text: str,
        missing_keywords: list[str],
        job_title: str,
    ) -> str:
        keywords = ", ".join(missing_keywords[:12]) or "role-specific tooling"
        return (
            f"{resume_text.strip()}\n\n"
            f"--- ATS Keyword Addendum (target: {job_title}) ---\n"
            f"Additional aligned keywords to weave into experience bullets: {keywords}.\n"
            "Reframe production ownership, incident response, and observability outcomes "
            "using metrics (MTTR, SLO attainment, alert noise reduction)."
        )

    @staticmethod
    def _deterministic_cover_letter(
        *,
        resume_text: str,
        job_title: str,
        company: str,
        missing_keywords: list[str],
    ) -> str:
        snippet = resume_text.strip().split("\n")[0][:240]
        skills = ", ".join(missing_keywords[:6])
        return (
            f"Dear Hiring Manager,\n\n"
            f"I am writing to apply for the {job_title} role at {company}. "
            f"{snippet}\n\n"
            f"My background in observability and SRE aligns closely with your requirements. "
            f"I am prepared to emphasize {skills or 'the core stack in your posting'} "
            f"and demonstrate measurable impact in production reliability.\n\n"
            f"I would welcome the opportunity to discuss how I can contribute to {company}'s "
            f"platform and operations goals across the Gulf region.\n\n"
            f"Sincerely,\nObservability / SRE Candidate"
        )
