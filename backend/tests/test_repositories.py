"""Repository and schema unit tests (SQLite)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from app.core.security import hash_password
from app.models.application import JobApplication
from app.models.enums import ApplicationStatus, EmploymentType, JobSource, SkillCategory
from app.models.job import Job
from app.models.match import JobMatch
from app.models.profile import UserProfile
from app.models.user import User
from app.repositories import (
    ApplicationRepository,
    CompanyRepository,
    JobRepository,
    MatchRepository,
    ProfileRepository,
    SkillRepository,
    UserRepository,
)
from app.services.seed import run_seed, seed_sample_jobs, seed_skills
from app.utils.normalize import job_fingerprint
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_company_get_or_create_dedupes(db_session: AsyncSession) -> None:
    repo = CompanyRepository(db_session)
    a = await repo.get_or_create(name="Emirates NBD", country="UAE")
    b = await repo.get_or_create(name=" emirates   nbd ", country="UAE")
    assert a.id == b.id
    assert a.normalized_name == "emirates nbd"


@pytest.mark.asyncio
async def test_skill_get_or_create_and_list(db_session: AsyncSession) -> None:
    repo = SkillRepository(db_session)
    await repo.get_or_create(name="Grafana", category=SkillCategory.OBSERVABILITY)
    await repo.get_or_create(name="Python", category=SkillCategory.LANGUAGE)
    found = await repo.list_by_names(["grafana", "python", "missing"])
    assert {s.normalized_name for s in found} == {"grafana", "python"}


@pytest.mark.asyncio
async def test_job_upsert_by_fingerprint(db_session: AsyncSession) -> None:
    companies = CompanyRepository(db_session)
    jobs = JobRepository(db_session)
    company = await companies.get_or_create(name="Qatar Airways", country="Qatar")
    fp = job_fingerprint(
        title="Platform Engineer",
        company="Qatar Airways",
        country="Qatar",
        source_url="https://example.com/qa-1",
    )
    first = Job(
        company_id=company.id,
        title="Platform Engineer",
        description="Helm Terraform AWS",
        country="Qatar",
        source=JobSource.GULFTALENT,
        source_url="https://example.com/qa-1",
        external_id="qa-1",
        fingerprint=fp,
        employment_type=EmploymentType.FULL_TIME,
        is_active=True,
    )
    saved = await jobs.upsert_by_fingerprint(first)
    second = Job(
        company_id=company.id,
        title="Platform Engineer",
        description="Updated description with Kubernetes",
        country="Qatar",
        source=JobSource.GULFTALENT,
        source_url="https://example.com/qa-1",
        external_id="qa-1",
        fingerprint=fp,
        employment_type=EmploymentType.FULL_TIME,
        is_active=True,
        salary_max=Decimal("22000"),
        salary_currency="QAR",
    )
    updated = await jobs.upsert_by_fingerprint(second)
    assert updated.id == saved.id
    assert "Kubernetes" in updated.description
    assert updated.salary_max == Decimal("22000")


@pytest.mark.asyncio
async def test_profile_match_and_application_flow(db_session: AsyncSession) -> None:
    users = UserRepository(db_session)
    user = await users.add(
        User(
            email="candidate@example.com",
            hashed_password=hash_password("SecurePass1!"),
            full_name="Candidate",
            is_active=True,
        )
    )
    skills = SkillRepository(db_session)
    grafana = await skills.get_or_create(name="Grafana", category=SkillCategory.OBSERVABILITY)

    profiles = ProfileRepository(db_session)
    profile = UserProfile(
        user_id=user.id,
        display_name="Candidate",
        summary="Observability engineer",
        years_experience=9,
        target_countries=["UAE", "Qatar"],
        target_roles=["SRE"],
        skills=[grafana],
    )
    profile = await profiles.add(profile)

    companies = CompanyRepository(db_session)
    jobs = JobRepository(db_session)
    company = await companies.get_or_create(name="Ooredoo", country="Qatar")
    fp = job_fingerprint(
        title="SRE",
        company="Ooredoo",
        country="Qatar",
        source_url="https://example.com/ooredoo",
    )
    job = await jobs.add(
        Job(
            company_id=company.id,
            title="SRE",
            description="Grafana Prometheus Linux",
            country="Qatar",
            source=JobSource.BAYT,
            external_id="bayt-1",
            fingerprint=fp,
            skills=[grafana],
        )
    )

    matches = MatchRepository(db_session)
    match = await matches.upsert(
        JobMatch(
            job_id=job.id,
            profile_id=profile.id,
            match_score=Decimal("92.00"),
            explanation="Strong observability overlap",
            missing_skills=["OpenTelemetry"],
            resume_suggestions=["Quantify Dynatrace impact"],
            cover_letter="Dear hiring manager...",
        )
    )
    listed = await matches.list_for_profile(profile.id, min_score=90)
    assert len(listed) == 1
    assert listed[0].id == match.id

    apps = ApplicationRepository(db_session)
    application = await apps.add(
        JobApplication(
            user_id=user.id,
            job_id=job.id,
            status=ApplicationStatus.APPLIED,
            applied_at=datetime.now(UTC),
            notes="Applied via Bayt",
        )
    )
    tracked = await apps.list_for_user(user.id, status=ApplicationStatus.APPLIED)
    assert len(tracked) == 1
    assert tracked[0].id == application.id


@pytest.mark.asyncio
async def test_seed_skills_and_sample_jobs(db_session: AsyncSession) -> None:
    skills = await seed_skills(db_session)
    assert len(skills) >= 10
    jobs = await seed_sample_jobs(db_session)
    assert len(jobs) == 2
    # idempotent
    again = await seed_sample_jobs(db_session)
    assert {j.fingerprint for j in again} == {j.fingerprint for j in jobs}


@pytest.mark.asyncio
async def test_run_seed_creates_admin_profile(db_session: AsyncSession, settings) -> None:
    await run_seed(db_session, settings)
    await db_session.commit()
    profiles = ProfileRepository(db_session)
    users = UserRepository(db_session)
    admin = await users.get_by_email(settings.admin_email)
    assert admin is not None
    profile = await profiles.get_by_user_id(admin.id)
    assert profile is not None
    assert profile.years_experience >= 9
    assert "UAE" in profile.target_countries
