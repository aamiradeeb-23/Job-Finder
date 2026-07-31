"""Job posting model."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.database import Base
from app.models.enums import EmploymentType, JobSource
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.types import EmbeddingVector

if TYPE_CHECKING:
    from app.models.application import JobApplication
    from app.models.company import Company
    from app.models.match import JobMatch
    from app.models.skill import Skill


class Job(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_jobs_source_external_id"),
        UniqueConstraint("fingerprint", name="uq_jobs_fingerprint"),
        Index("ix_jobs_country", "country"),
        Index("ix_jobs_posted_at", "posted_at"),
        Index("ix_jobs_is_active", "is_active"),
        Index("ix_jobs_title", "title"),
        Index("ix_jobs_company_id", "company_id"),
        Index("ix_jobs_salary_max", "salary_max"),
    )

    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    country: Mapped[str | None] = mapped_column(String(64), nullable=True)
    city: Mapped[str | None] = mapped_column(String(128), nullable=True)
    salary_min: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    salary_max: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    salary_currency: Mapped[str | None] = mapped_column(String(8), nullable=True)
    salary_raw: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source: Mapped[JobSource] = mapped_column(
        Enum(JobSource, name="job_source", native_enum=False, length=32),
        nullable=False,
        index=True,
    )
    source_name: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    canonical_source_url: Mapped[str | None] = mapped_column(
        String(2048),
        nullable=True,
        index=True,
    )
    company_careers_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    employment_type: Mapped[EmploymentType] = mapped_column(
        Enum(EmploymentType, name="employment_type", native_enum=False, length=32),
        default=EmploymentType.FULL_TIME,
        nullable=False,
    )
    location: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    posted_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    scraped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    visa_sponsorship: Mapped[bool | None] = mapped_column(Boolean, nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    raw_payload: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        nullable=True,
    )
    embedding: Mapped[list[float] | None] = mapped_column(
        EmbeddingVector(),
        nullable=True,
    )

    company: Mapped[Company | None] = relationship("Company", back_populates="jobs")
    skills: Mapped[list[Skill]] = relationship(
        "Skill",
        secondary="job_skills",
        back_populates="jobs",
    )
    matches: Mapped[list[JobMatch]] = relationship(
        "JobMatch",
        back_populates="job",
        cascade="all, delete-orphan",
    )
    applications: Mapped[list[JobApplication]] = relationship(
        "JobApplication",
        back_populates="job",
        cascade="all, delete-orphan",
    )

    @property
    def apply_url(self) -> str | None:
        """HTTP(S) URL used by clients for Apply/Open actions."""
        from app.utils.sourcing import is_http_url

        for candidate in (self.canonical_source_url, self.source_url, self.company_careers_url):
            if is_http_url(candidate):
                return candidate.strip() if candidate else None
        return None

    @property
    def canonical_url(self) -> str | None:
        """Canonical preserved apply URL (alias of canonical_source_url when HTTP)."""
        from app.utils.sourcing import is_http_url

        if is_http_url(self.canonical_source_url):
            return self.canonical_source_url.strip() if self.canonical_source_url else None
        return self.apply_url

    def __repr__(self) -> str:
        return f"<Job id={self.id} title={self.title!r} source={self.source}>"
