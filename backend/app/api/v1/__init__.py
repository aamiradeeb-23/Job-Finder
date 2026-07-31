"""API v1 router aggregation."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import analytics, applications, auth, health, jobs, resume, scrapers

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(scrapers.router)
api_router.include_router(resume.router)
api_router.include_router(jobs.router)
api_router.include_router(applications.companies_router)
api_router.include_router(applications.applications_router)
api_router.include_router(analytics.router)
