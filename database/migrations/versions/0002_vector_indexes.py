"""Optional pgvector HNSW indexes for semantic search.

Revision ID: 0002_vector_indexes
Revises: 0001_initial_schema
Create Date: 2026-07-31
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0002_vector_indexes"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # HNSW is supported on empty tables in modern pgvector builds.
    op.execute(
        """
        DO $$
        BEGIN
            CREATE INDEX IF NOT EXISTS ix_jobs_embedding_cosine
                ON jobs USING hnsw (embedding vector_cosine_ops);
            CREATE INDEX IF NOT EXISTS ix_user_profiles_embedding_cosine
                ON user_profiles USING hnsw (embedding vector_cosine_ops);
        EXCEPTION
            WHEN undefined_object THEN
                RAISE NOTICE 'pgvector HNSW ops unavailable — skipping vector indexes';
            WHEN feature_not_supported THEN
                RAISE NOTICE 'HNSW not supported — skipping vector indexes';
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_jobs_embedding_cosine")
    op.execute("DROP INDEX IF EXISTS ix_user_profiles_embedding_cosine")
