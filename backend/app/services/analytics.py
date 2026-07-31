"""Analytics aggregation service."""

from __future__ import annotations

from collections import Counter
from datetime import date
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.company import Company
from app.models.job import Job
from app.models.skill import JobSkill, Skill
from app.repositories.profile import ProfileRepository
from app.schemas.analytics import (
    AnalyticsOverview,
    CountryCount,
    HiringTrendPoint,
    SalaryByCountry,
    SkillCount,
    SkillGapItem,
)
from app.services.matching import compute_match_score
from app.utils.normalize import normalize_name


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def overview(self, user_id: UUID | None = None) -> AnalyticsOverview:
        total_jobs = await self.session.scalar(select(func.count()).select_from(Job)) or 0
        active_jobs = await self.session.scalar(
            select(func.count()).select_from(Job).where(Job.is_active.is_(True))
        ) or 0
        total_companies = await self.session.scalar(select(func.count()).select_from(Company)) or 0

        # Top skills
        skill_rows = await self.session.execute(
            select(Skill.name, func.count(JobSkill.job_id))
            .join(JobSkill, JobSkill.skill_id == Skill.id)
            .group_by(Skill.name)
            .order_by(func.count(JobSkill.job_id).desc())
            .limit(12)
        )
        top_skills = [SkillCount(skill=name, count=int(cnt)) for name, cnt in skill_rows.all()]

        # Hiring by country
        country_rows = await self.session.execute(
            select(Job.country, func.count(Job.id))
            .where(Job.country.is_not(None), Job.is_active.is_(True))
            .group_by(Job.country)
            .order_by(func.count(Job.id).desc())
        )
        hiring_by_country = [
            CountryCount(country=c or "Unknown", count=int(n)) for c, n in country_rows.all()
        ]

        # Salary by country (use salary_max)
        salary_rows = await self.session.execute(
            select(
                Job.country,
                func.avg(Job.salary_max),
                func.max(Job.salary_max),
                func.count(Job.id),
                func.max(Job.salary_currency),
            )
            .where(Job.salary_max.is_not(None), Job.country.is_not(None))
            .group_by(Job.country)
        )
        salary_by_country = [
            SalaryByCountry(
                country=c or "Unknown",
                avg_salary=float(avg or 0),
                max_salary=float(mx or 0),
                job_count=int(cnt),
                currency=cur,
            )
            for c, avg, mx, cnt, cur in salary_rows.all()
        ]

        # Hiring trends by posted_at month
        jobs_dates = await self.session.execute(
            select(Job.posted_at, Job.created_at).where(Job.is_active.is_(True))
        )
        trend_counter: Counter[str] = Counter()
        for posted_at, created_at in jobs_dates.all():
            d: date | None = posted_at or (created_at.date() if created_at else None)
            if d is None:
                continue
            trend_counter[f"{d.year}-{d.month:02d}"] += 1
        hiring_trends = [
            HiringTrendPoint(period=period, count=count)
            for period, count in sorted(trend_counter.items())[-8:]
        ]

        # Top companies by open jobs
        company_rows = await self.session.execute(
            select(Company.name, Company.country, func.count(Job.id))
            .join(Job, Job.company_id == Company.id)
            .where(Job.is_active.is_(True))
            .group_by(Company.id)
            .order_by(func.count(Job.id).desc())
            .limit(10)
        )
        top_companies = [
            {"name": name, "country": country, "open_jobs": int(cnt)}
            for name, country, cnt in company_rows.all()
        ]

        # Skill gaps vs profile
        profile = None
        avg_match = None
        if user_id is not None:
            profile = await ProfileRepository(self.session).get_by_user_id(user_id)
            jobs_result = await self.session.execute(
                select(Job)
                .where(Job.is_active.is_(True))
                .options(selectinload(Job.skills))
                .limit(100)
            )
            scores = [compute_match_score(j, profile) for j in jobs_result.scalars().all()]
            if scores:
                avg_match = round(sum(scores) / len(scores), 1)

        owned = {normalize_name(s.name) for s in (profile.skills if profile else [])}
        skill_gaps = [
            SkillGapItem(
                skill=item.skill,
                demand=item.count,
                in_profile=normalize_name(item.skill) in owned,
            )
            for item in top_skills
        ]

        return AnalyticsOverview(
            total_jobs=int(total_jobs),
            active_jobs=int(active_jobs),
            total_companies=int(total_companies),
            avg_match_score=avg_match,
            top_skills=top_skills,
            hiring_by_country=hiring_by_country,
            salary_by_country=salary_by_country,
            skill_gaps=skill_gaps,
            hiring_trends=hiring_trends,
            top_companies=top_companies,
        )
