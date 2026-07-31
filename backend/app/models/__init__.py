"""ORM model exports — import this package to register metadata."""

from app.models.application import JobApplication
from app.models.company import Company
from app.models.enums import ApplicationStatus, EmploymentType, JobSource, SkillCategory
from app.models.job import Job
from app.models.match import JobMatch
from app.models.profile import UserProfile
from app.models.skill import JobSkill, ProfileSkill, Skill
from app.models.user import User

__all__ = [
    "ApplicationStatus",
    "Company",
    "EmploymentType",
    "Job",
    "JobApplication",
    "JobMatch",
    "JobSkill",
    "JobSource",
    "ProfileSkill",
    "Skill",
    "SkillCategory",
    "User",
    "UserProfile",
]
