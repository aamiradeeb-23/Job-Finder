"""Initial schema additions for job aggregation fields.

Revision ID: 0003_job_aggregation_fields
Revises: 0002_vector_indexes
Create Date: 2026-07-31
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_job_aggregation_fields"
down_revision: Union[str, None] = "0002_vector_indexes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("jobs", sa.Column("source_name", sa.String(length=64), nullable=True))
    op.add_column("jobs", sa.Column("company_careers_url", sa.String(length=2048), nullable=True))
    op.add_column("jobs", sa.Column("location", sa.String(length=255), nullable=True))
    op.add_column("jobs", sa.Column("visa_sponsorship", sa.Boolean(), nullable=True))
    op.add_column(
        "jobs",
        sa.Column("canonical_source_url", sa.String(length=2048), nullable=True),
    )
    op.create_index("ix_jobs_source_name", "jobs", ["source_name"])
    op.create_index("ix_jobs_location", "jobs", ["location"])
    op.create_index("ix_jobs_visa_sponsorship", "jobs", ["visa_sponsorship"])
    op.create_index("ix_jobs_canonical_source_url", "jobs", ["canonical_source_url"])

    # Backfill from existing columns
    op.execute(
        """
        UPDATE jobs
        SET
          source_name = CASE source
            WHEN 'bayt' THEN 'Bayt'
            WHEN 'naukrigulf' THEN 'Naukrigulf'
            WHEN 'gulftalent' THEN 'GulfTalent'
            WHEN 'indeed' THEN 'Indeed'
            WHEN 'careers' THEN 'Company Careers'
            WHEN 'manual' THEN 'Manual'
            ELSE INITCAP(source)
          END,
          location = NULLIF(TRIM(CONCAT_WS(', ', NULLIF(city, ''), NULLIF(country, ''))), ''),
          canonical_source_url = source_url
        WHERE source_name IS NULL
        """
    )


def downgrade() -> None:
    op.drop_index("ix_jobs_canonical_source_url", table_name="jobs")
    op.drop_index("ix_jobs_visa_sponsorship", table_name="jobs")
    op.drop_index("ix_jobs_location", table_name="jobs")
    op.drop_index("ix_jobs_source_name", table_name="jobs")
    op.drop_column("jobs", "canonical_source_url")
    op.drop_column("jobs", "visa_sponsorship")
    op.drop_column("jobs", "location")
    op.drop_column("jobs", "company_careers_url")
    op.drop_column("jobs", "source_name")
