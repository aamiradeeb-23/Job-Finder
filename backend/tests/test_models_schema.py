"""ORM metadata / table presence tests."""

from __future__ import annotations

from app.core.database import Base
from app.models import (
    Company,
    Job,
    JobApplication,
    JobMatch,
    Skill,
    User,
    UserProfile,
)


def test_expected_tables_registered() -> None:
    tables = set(Base.metadata.tables)
    expected = {
        "users",
        "companies",
        "skills",
        "jobs",
        "job_skills",
        "user_profiles",
        "profile_skills",
        "job_matches",
        "job_applications",
    }
    assert expected.issubset(tables)


def test_uuid_and_audit_columns() -> None:
    for model in (User, Company, Skill, Job, UserProfile, JobMatch, JobApplication):
        columns = {c.name for c in model.__table__.columns}
        assert "id" in columns
        assert "created_at" in columns
        assert "updated_at" in columns


def test_job_has_embedding_column() -> None:
    assert "embedding" in {c.name for c in Job.__table__.columns}
    assert "embedding" in {c.name for c in UserProfile.__table__.columns}
