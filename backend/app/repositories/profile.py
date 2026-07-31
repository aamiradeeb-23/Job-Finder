"""User profile repository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.profile import UserProfile
from app.repositories.base import BaseRepository


class ProfileRepository(BaseRepository[UserProfile]):
    model = UserProfile

    async def get_by_user_id(self, user_id: UUID) -> UserProfile | None:
        result = await self.session.execute(
            select(UserProfile)
            .where(UserProfile.user_id == user_id)
            .options(selectinload(UserProfile.skills))
        )
        return result.scalar_one_or_none()

    async def get_with_skills(self, profile_id: UUID) -> UserProfile | None:
        result = await self.session.execute(
            select(UserProfile)
            .where(UserProfile.id == profile_id)
            .options(selectinload(UserProfile.skills))
        )
        return result.scalar_one_or_none()
