"""Job ↔ profile match score model."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    ForeignKey,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.job import Job
    from app.models.profile import UserProfile

JsonType = JSON().with_variant(JSONB(), "postgresql")


class JobMatch(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "job_matches"
    __table_args__ = (
        UniqueConstraint("job_id", "profile_id", name="uq_job_matches_job_profile"),
        Index("ix_job_matches_score", "match_score"),
        Index("ix_job_matches_profile_id", "profile_id"),
        Index("ix_job_matches_job_id", "job_id"),
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    match_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    semantic_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    skills_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    title_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    location_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    missing_skills: Mapped[list[Any]] = mapped_column(JsonType, nullable=False, default=list)
    resume_suggestions: Mapped[list[Any]] = mapped_column(JsonType, nullable=False, default=list)
    cover_letter: Mapped[str | None] = mapped_column(Text, nullable=True)

    job: Mapped[Job] = relationship("Job", back_populates="matches")
    profile: Mapped[UserProfile] = relationship("UserProfile", back_populates="matches")

    def __repr__(self) -> str:
        return f"<JobMatch id={self.id} score={self.match_score}>"
