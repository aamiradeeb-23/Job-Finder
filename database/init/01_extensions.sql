-- Gulf SRE Job Intelligence
-- Runs on first Postgres container init (docker-entrypoint-initdb.d)
-- Full schema arrives in Module 3 (Alembic). This only enables pgvector.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
