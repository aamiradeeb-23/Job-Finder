"""Lightweight match scoring for dashboard (no LLM required)."""

from __future__ import annotations

from decimal import Decimal

from app.models.job import Job
from app.models.profile import UserProfile
from app.scrapers.parsing import GCC_COUNTRIES
from app.utils.normalize import normalize_name


def compute_match_score(job: Job, profile: UserProfile | None) -> float:
    """
    Heuristic match score aligned with architecture weights:
    skills 35%, title 15%, location 10%, semantic placeholder 40% →
    redistributed when no embedding: skills 55%, title 25%, location 20%.
    """
    if profile is None:
        return 0.0

    profile_skills = {normalize_name(s.name) for s in (profile.skills or [])}
    job_skills = {normalize_name(s.name) for s in (job.skills or [])}
    if job_skills:
        overlap = len(profile_skills & job_skills) / len(job_skills)
    else:
        # fallback: scan description for profile skills
        desc = (job.description or "").lower()
        hits = sum(1 for s in profile_skills if s and s in desc)
        overlap = hits / max(len(profile_skills), 1)

    title = normalize_name(job.title or "")
    roles = [normalize_name(r) for r in (profile.target_roles or [])]
    title_hit = 1.0 if any(r and (r in title or title in r) for r in roles) else 0.35
    if any(token in title for token in ("sre", "observability", "reliability", "platform", "devops")):
        title_hit = max(title_hit, 0.75)

    countries = {normalize_name(c) for c in (profile.target_countries or [])}
    job_country = normalize_name(job.country or "")
    if job_country and job_country in countries:
        location_hit = 1.0
    elif job.country and job.country in GCC_COUNTRIES:
        location_hit = 0.6
    else:
        location_hit = 0.2

    score = 100 * (0.55 * overlap + 0.25 * title_hit + 0.20 * location_hit)
    return round(float(min(max(score, 0.0), 100.0)), 1)


def as_decimal_score(score: float) -> Decimal:
    return Decimal(str(score))
