"""Shared API response schemas."""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ErrorDetail(APIModel):
    code: str
    message: str
    details: dict[str, Any] | list[Any] = Field(default_factory=dict)
    correlation_id: str | None = None


class ErrorResponse(APIModel):
    error: ErrorDetail


class MessageResponse(APIModel):
    message: str


class DataResponse(APIModel, Generic[T]):
    data: T
