"""Analytics response schemas."""

from __future__ import annotations

from app.schemas.common import APIModel


class SkillCount(APIModel):
    skill: str
    count: int


class CountryCount(APIModel):
    country: str
    count: int


class SalaryByCountry(APIModel):
    country: str
    avg_salary: float
    max_salary: float
    currency: str | None = None
    job_count: int


class HiringTrendPoint(APIModel):
    period: str
    count: int


class SkillGapItem(APIModel):
    skill: str
    demand: int
    in_profile: bool


class AnalyticsOverview(APIModel):
    total_jobs: int
    active_jobs: int
    total_companies: int
    avg_match_score: float | None = None
    top_skills: list[SkillCount]
    hiring_by_country: list[CountryCount]
    salary_by_country: list[SalaryByCountry]
    skill_gaps: list[SkillGapItem]
    hiring_trends: list[HiringTrendPoint]
    top_companies: list[dict]
