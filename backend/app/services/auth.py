"""Authentication and user bootstrap services."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import TokenResponse, UserCreate, UserLogin, UserRead

logger = get_logger(__name__)


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email.lower()))
    return result.scalar_one_or_none()


async def register_user(db: AsyncSession, payload: UserCreate) -> User:
    existing = await get_user_by_email(db, payload.email)
    if existing is not None:
        raise ConflictError("Email already registered")

    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        is_active=True,
        is_superuser=False,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    logger.info("user registered", extra={"user_id": str(user.id)})
    return user


async def authenticate_user(db: AsyncSession, payload: UserLogin) -> User:
    user = await get_user_by_email(db, payload.email)
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise UnauthorizedError("User account is inactive")
    return user


def issue_token_response(user: User, settings: Settings | None = None) -> TokenResponse:
    settings = settings or get_settings()
    token = create_access_token(
        subject=user.id,
        extra_claims={"email": user.email, "is_superuser": user.is_superuser},
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=UserRead.model_validate(user),
    )


async def ensure_admin_user(db: AsyncSession, settings: Settings | None = None) -> User:
    """Idempotently bootstrap the admin account from settings."""
    settings = settings or get_settings()
    existing = await get_user_by_email(db, settings.admin_email)
    if existing is not None:
        return existing

    admin = User(
        email=settings.admin_email.lower(),
        hashed_password=hash_password(settings.admin_password),
        full_name="Administrator",
        is_active=True,
        is_superuser=True,
    )
    db.add(admin)
    await db.flush()
    await db.refresh(admin)
    logger.info("bootstrap admin user created", extra={"user_id": str(admin.id)})
    return admin
