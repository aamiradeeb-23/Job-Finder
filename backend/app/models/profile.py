"""Candidate user profile model."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.types import EmbeddingVector

if TYPE_CHECKING:
    from app.models.match import JobMatch
    from app.models.skill import Skill
    from app.models.user import User

JsonType = JSON().with_variant(JSONB(), "postgresql")


class UserProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "user_profiles"
    __table_args__ = (UniqueConstraint("user_id", name="uq_user_profiles_user_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    headline: Mapped[str | None] = mapped_column(String(255), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    years_experience: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    resume_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_countries: Mapped[list[Any]] = mapped_column(JsonType, nullable=False, default=list)
    target_roles: Mapped[list[Any]] = mapped_column(JsonType, nullable=False, default=list)
    profile_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVector(), nullable=True)

    user: Mapped[User] = relationship("User", back_populates="profile")
    skills: Mapped[list[Skill]] = relationship(
        "Skill",
        secondary="profile_skills",
        back_populates="profiles",
    )
    matches: Mapped[list[JobMatch]] = relationship(
        "JobMatch",
        back_populates="profile",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<UserProfile id={self.id} user_id={self.user_id}>"
