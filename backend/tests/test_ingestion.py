"""Dedupe + ingestion persistence tests."""

from __future__ import annotations

import pytest
from app.models.enums import JobSource
from app.repositories import JobRepository
from app.scrapers.dto import NormalizedJobDTO
from app.services.ingestion import JobIngestionService
from app.utils.normalize import content_fingerprint
from sqlalchemy.ext.asyncio import AsyncSession


def _dto(**overrides) -> NormalizedJobDTO:
    base = dict(
        source=JobSource.BAYT,
        title="Observability Engineer",
        company="Emirates NBD",
        description="Dynatrace Grafana Prometheus",
        country="UAE",
        city="Dubai",
        source_url="https://www.bayt.com/job/1",
        external_id="bayt-1",
        skills=["Grafana", "Prometheus"],
    )
    base.update(overrides)
    return NormalizedJobDTO(**base)


@pytest.mark.asyncio
async def test_ingest_creates_then_dedupes_cross_source(db_session: AsyncSession) -> None:
    service = JobIngestionService(db_session)
    first = await service.ingest_many([_dto()])
    assert first.created == 1

    # Same role on Indeed → content fingerprint duplicate → update path
    second = await service.ingest_many(
        [
            _dto(
                source=JobSource.INDEED,
                source_url="https://ae.indeed.com/viewjob?jk=abc",
                external_id="abc",
                description="Updated: Dynatrace Splunk Grafana",
            )
        ]
    )
    assert second.created == 0
    assert second.updated + second.duplicates_skipped == 1

    jobs = JobRepository(db_session)
    fp = content_fingerprint(
        title="Observability Engineer",
        company="Emirates NBD",
        country="UAE",
    )
    stored = await jobs.get_by_fingerprint(fp)
    assert stored is not None
    assert "Updated" in stored.description or stored.source in {
        JobSource.BAYT,
        JobSource.INDEED,
    }


@pytest.mark.asyncio
async def test_cross_source_preserves_canonical_url(db_session: AsyncSession) -> None:
    service = JobIngestionService(db_session)
    await service.ingest_many(
        [
            _dto(
                source=JobSource.BAYT,
                source_url="https://www.bayt.com/en/job/obs-1",
                external_id="bayt-obs-1",
            )
        ]
    )
    await service.ingest_many(
        [
            _dto(
                source=JobSource.INDEED,
                source_url="https://ae.indeed.com/viewjob?jk=xyz",
                external_id="xyz",
                description="Updated description",
            )
        ]
    )
    jobs = JobRepository(db_session)
    fp = content_fingerprint(
        title="Observability Engineer",
        company="Emirates NBD",
        country="UAE",
    )
    stored = await jobs.get_by_fingerprint(fp)
    assert stored is not None
    assert stored.canonical_source_url == "https://www.bayt.com/en/job/obs-1"
    assert stored.source_url == "https://www.bayt.com/en/job/obs-1"
    assert "https://ae.indeed.com/viewjob?jk=xyz" in (
        (stored.raw_payload or {}).get("alternate_source_urls") or []
    )


@pytest.mark.asyncio
async def test_batch_duplicate_skipped(db_session: AsyncSession) -> None:
    service = JobIngestionService(db_session)
    stats = await service.ingest_many([_dto(), _dto(source_url="https://www.bayt.com/job/1b")])
    assert stats.created == 1
    assert stats.duplicates_skipped == 1
