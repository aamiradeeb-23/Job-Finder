"""Domain enums used by ORM models."""

from __future__ import annotations

import enum


class JobSource(str, enum.Enum):
    BAYT = "bayt"
    NAUKRIGULF = "naukrigulf"
    GULFTALENT = "gulftalent"
    INDEED = "indeed"
    CAREERS = "careers"
    MANUAL = "manual"


class EmploymentType(str, enum.Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    TEMPORARY = "temporary"
    INTERNSHIP = "internship"
    OTHER = "other"


class ApplicationStatus(str, enum.Enum):
    WISHLIST = "wishlist"
    APPLIED = "applied"
    INTERVIEWING = "interviewing"
    OFFERED = "offered"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class SkillCategory(str, enum.Enum):
    OBSERVABILITY = "observability"
    CLOUD = "cloud"
    INFRA = "infra"
    LANGUAGE = "language"
    PRACTICE = "practice"
    OTHER = "other"
