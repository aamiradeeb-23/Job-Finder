"""Database seed helpers for skills, profile, and sample jobs."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.models.enums import EmploymentType, JobSource, SkillCategory
from app.models.job import Job
from app.models.profile import UserProfile
from app.repositories import (
    CompanyRepository,
    JobRepository,
    ProfileRepository,
    SkillRepository,
)
from app.services.auth import ensure_admin_user, get_user_by_email
from app.utils.normalize import job_fingerprint
from app.utils.sourcing import build_location, detect_visa_sponsorship, source_display_name

logger = get_logger(__name__)

PROFILE_SEED_PATH = Path(__file__).resolve().parents[1] / "core" / "profile.seed.json"

SKILL_CATEGORY_MAP: dict[str, SkillCategory] = {
    "dynatrace observability": SkillCategory.OBSERVABILITY,
    "splunk enterprise": SkillCategory.OBSERVABILITY,
    "splunk observability cloud": SkillCategory.OBSERVABILITY,
    "appdynamics": SkillCategory.OBSERVABILITY,
    "grafana": SkillCategory.OBSERVABILITY,
    "prometheus": SkillCategory.OBSERVABILITY,
    "opentelemetry": SkillCategory.OBSERVABILITY,
    "linux": SkillCategory.INFRA,
    "aws": SkillCategory.CLOUD,
    "terraform": SkillCategory.INFRA,
    "helm": SkillCategory.INFRA,
    "python": SkillCategory.LANGUAGE,
    "incident management": SkillCategory.PRACTICE,
    "sre": SkillCategory.PRACTICE,
    "monitoring": SkillCategory.OBSERVABILITY,
    "production support": SkillCategory.PRACTICE,
}


def load_profile_seed() -> dict:
    with PROFILE_SEED_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


async def seed_skills(session: AsyncSession, skill_names: list[str] | None = None) -> list:
    repo = SkillRepository(session)
    seed = load_profile_seed()
    names = skill_names or list(seed["skills"])
    skills = []
    for name in names:
        category = SKILL_CATEGORY_MAP.get(name.lower(), SkillCategory.OTHER)
        skill = await repo.get_or_create(name=name, category=category)
        skills.append(skill)
    logger.info("seeded %s skills", len(skills))
    return skills


async def seed_admin_profile(
    session: AsyncSession,
    settings: Settings | None = None,
) -> UserProfile:
    settings = settings or get_settings()
    seed = load_profile_seed()
    admin = await ensure_admin_user(session, settings)
    profile_repo = ProfileRepository(session)
    existing = await profile_repo.get_by_user_id(admin.id)
    if existing is not None:
        return existing

    skills = await seed_skills(session, seed["skills"])
    profile = UserProfile(
        user_id=admin.id,
        display_name=admin.full_name or seed["name"],
        headline="Observability / SRE Engineer",
        summary=seed["summary"],
        years_experience=int(seed["years_experience"]),
        resume_text=seed["summary"],
        target_countries=list(seed["target_countries"]),
        target_roles=list(seed["target_roles"]),
        profile_version=seed.get("profile_version", "1.0.0"),
    )
    profile.skills = skills
    profile = await profile_repo.add(profile)
    logger.info("seeded admin profile id=%s", profile.id)
    return profile


async def seed_sample_jobs(session: AsyncSession) -> list[Job]:
    """Idempotent demo jobs for local development / tests."""
    company_repo = CompanyRepository(session)
    job_repo = JobRepository(session)
    skill_repo = SkillRepository(session)

    samples = [
        {
            "company": "Emirates NBD",
            "country": "UAE",
            "city": "Dubai",
            "title": "Observability Engineer",
            "description": (
                "Own Dynatrace, Grafana, Prometheus and OpenTelemetry across "
                "production banking platforms. Partner with SRE on incident management. "
                "Visa sponsorship available for qualified candidates."
            ),
            "skills": ["Dynatrace Observability", "Grafana", "Prometheus", "OpenTelemetry", "SRE"],
            "salary_min": Decimal("25000"),
            "salary_max": Decimal("35000"),
            "salary_currency": "AED",
            "source": JobSource.CAREERS,
            "external_id": "seed-obs-001",
            # Real careers portal — used for source_url / apply_url / canonical_url
            "source_url": "https://www.emiratesnbd.com/en/careers",
            "company_careers_url": "https://www.emiratesnbd.com/en/careers",
        },
        {
            "company": "Saudi Aramco Digital",
            "country": "Saudi Arabia",
            "city": "Dhahran",
            "title": "Site Reliability Engineer",
            "description": (
                "SRE role focused on Splunk Enterprise, AWS, Terraform, Helm and "
                "Python automation for critical observability pipelines. "
                "Relocation / work visa support may be available."
            ),
            "skills": ["Splunk Enterprise", "AWS", "Terraform", "Helm", "Python", "SRE"],
            "salary_min": Decimal("20000"),
            "salary_max": Decimal("30000"),
            "salary_currency": "SAR",
            "source": JobSource.CAREERS,
            "external_id": "seed-sre-001",
            "source_url": "https://aramcodigital.com/careers",
            "company_careers_url": "https://aramcodigital.com/careers",
        },
    ]

    created: list[Job] = []
    for item in samples:
        company = await company_repo.get_or_create(
            name=item["company"],
            country=item["country"],
            city=item["city"],
            website=item.get("company_careers_url") or item["source_url"],
        )
        fingerprint = job_fingerprint(
            title=item["title"],
            company=item["company"],
            country=item["country"],
            source_url=item["source_url"],
        )
        existing = await job_repo.get_by_fingerprint(fingerprint)
        if existing is None:
            # Upgrade older seed rows that used seed:// URLs
            existing = await job_repo.get_by_source_external(
                JobSource.MANUAL,
                item["external_id"],
            ) or await job_repo.get_by_source_external(
                JobSource.CAREERS,
                item["external_id"],
            )
        if existing is not None:
            existing.source = item["source"]
            existing.source_name = source_display_name(item["source"])
            existing.source_url = item["source_url"]
            existing.canonical_source_url = item["source_url"]
            existing.company_careers_url = item.get("company_careers_url") or item["source_url"]
            existing.external_id = item["external_id"]
            existing.fingerprint = fingerprint
            existing.location = build_location(item["city"], item["country"])
            existing.visa_sponsorship = detect_visa_sponsorship(item["description"])
            await session.flush()
            created.append(existing)
            continue

        skills = []
        for skill_name in item["skills"]:
            skills.append(
                await skill_repo.get_or_create(
                    name=skill_name,
                    category=SKILL_CATEGORY_MAP.get(skill_name.lower(), SkillCategory.OTHER),
                )
            )

        job = Job(
            company_id=company.id,
            title=item["title"],
            description=item["description"],
            country=item["country"],
            city=item["city"],
            location=build_location(item["city"], item["country"]),
            salary_min=item["salary_min"],
            salary_max=item["salary_max"],
            salary_currency=item["salary_currency"],
            salary_raw=f"{item['salary_min']}-{item['salary_max']} {item['salary_currency']}",
            source=item["source"],
            source_name=source_display_name(item["source"]),
            source_url=item["source_url"],
            canonical_source_url=item["source_url"],
            company_careers_url=item.get("company_careers_url") or item["source_url"],
            external_id=item["external_id"],
            fingerprint=fingerprint,
            employment_type=EmploymentType.FULL_TIME,
            posted_at=date.today(),
            visa_sponsorship=detect_visa_sponsorship(item["description"]),
            is_active=True,
            skills=skills,
        )
        created.append(await job_repo.add(job))

    logger.info("seeded %s sample jobs", len(created))
    return created


async def run_seed(session: AsyncSession, settings: Settings | None = None) -> None:
    """Full idempotent seed used at application startup (dev) and CLI."""
    settings = settings or get_settings()
    await seed_admin_profile(session, settings)
    if settings.app_env in ("development", "test"):
        await seed_sample_jobs(session)
    # Ensure admin still resolvable after seed
    admin = await get_user_by_email(session, settings.admin_email)
    if admin is None:
        await ensure_admin_user(session, settings)
