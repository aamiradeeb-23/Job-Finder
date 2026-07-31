"""Authentication endpoints."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.core.config import get_settings
from app.core.deps import CurrentUser, DbSession
from app.schemas.auth import TokenResponse, UserCreate, UserLogin, UserRead
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(payload: UserCreate, db: DbSession) -> TokenResponse:
    user = await auth_service.register_user(db, payload)
    return auth_service.issue_token_response(user, get_settings())


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and obtain JWT",
)
async def login(payload: UserLogin, db: DbSession) -> TokenResponse:
    user = await auth_service.authenticate_user(db, payload)
    return auth_service.issue_token_response(user, get_settings())


@router.get(
    "/me",
    response_model=UserRead,
    summary="Current authenticated user",
)
async def me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)
