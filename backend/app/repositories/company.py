"""Company repository."""

from __future__ import annotations

from sqlalchemy import select

from app.models.company import Company
from app.repositories.base import BaseRepository
from app.utils.normalize import normalize_name


class CompanyRepository(BaseRepository[Company]):
    model = Company

    async def get_by_normalized_name(self, name: str) -> Company | None:
        normalized = normalize_name(name)
        result = await self.session.execute(
            select(Company).where(Company.normalized_name == normalized)
        )
        return result.scalar_one_or_none()

    async def get_or_create(
        self,
        *,
        name: str,
        country: str | None = None,
        website: str | None = None,
        city: str | None = None,
    ) -> Company:
        existing = await self.get_by_normalized_name(name)
        if existing is not None:
            if website and existing.website != website:
                existing.website = website
                await self.session.flush()
            if country and not existing.country:
                existing.country = country
            if city and not existing.city:
                existing.city = city
            return existing
        company = Company(
            name=name.strip(),
            normalized_name=normalize_name(name),
            country=country,
            website=website,
            city=city,
        )
        return await self.add(company)
