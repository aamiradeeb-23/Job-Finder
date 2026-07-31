"""Skill repository."""

from __future__ import annotations

from sqlalchemy import select

from app.models.enums import SkillCategory
from app.models.skill import Skill
from app.repositories.base import BaseRepository
from app.utils.normalize import normalize_name


class SkillRepository(BaseRepository[Skill]):
    model = Skill

    async def get_by_normalized_name(self, name: str) -> Skill | None:
        result = await self.session.execute(
            select(Skill).where(Skill.normalized_name == normalize_name(name))
        )
        return result.scalar_one_or_none()

    async def get_or_create(
        self,
        *,
        name: str,
        category: SkillCategory = SkillCategory.OTHER,
    ) -> Skill:
        existing = await self.get_by_normalized_name(name)
        if existing is not None:
            return existing
        skill = Skill(
            name=name.strip(),
            normalized_name=normalize_name(name),
            category=category,
        )
        return await self.add(skill)

    async def list_by_names(self, names: list[str]) -> list[Skill]:
        normalized = [normalize_name(n) for n in names]
        if not normalized:
            return []
        result = await self.session.execute(
            select(Skill).where(Skill.normalized_name.in_(normalized))
        )
        return list(result.scalars().all())
