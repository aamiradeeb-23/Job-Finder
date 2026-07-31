"""Dialect-aware pgvector column for Postgres + JSON fallback (SQLite tests)."""

from __future__ import annotations

from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON
from sqlalchemy.types import TypeDecorator, TypeEngine

# text-embedding-3-small default dimension
DEFAULT_EMBEDDING_DIM = 1536


class EmbeddingVector(TypeDecorator):
    """Store embeddings as pgvector on PostgreSQL; JSON list on other dialects."""

    impl = JSON
    cache_ok = True

    def __init__(self, dim: int = DEFAULT_EMBEDDING_DIM) -> None:
        super().__init__()
        self.dim = dim

    def load_dialect_impl(self, dialect: Any) -> TypeEngine[Any]:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Vector(self.dim))
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: Any, dialect: Any) -> Any:
        if value is None:
            return None
        if dialect.name != "postgresql" and hasattr(value, "tolist"):
            return value.tolist()
        return value

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        return value
