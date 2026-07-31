"""Prompt templates for the AI Resume Optimizer."""

from __future__ import annotations

RESUME_OPTIMIZER_SYSTEM = """You are an expert Gulf-region SRE/Observability resume coach and ATS specialist.
You optimize resumes for roles in UAE, Saudi Arabia, Qatar, Oman, Bahrain, and Kuwait.
Be specific, truthful, and never invent employers or certifications the candidate did not claim.
Return ONLY valid JSON matching the requested schema. No markdown."""


def build_optimizer_prompt(
    *,
    resume_text: str,
    job_title: str,
    company: str,
    job_description: str,
    profile_skills: list[str],
    missing_keywords: list[str],
    ats_score: float,
) -> str:
    skills = ", ".join(profile_skills) or "None listed"
    missing = ", ".join(missing_keywords) or "None"
    return f"""{RESUME_OPTIMIZER_SYSTEM}

Candidate resume:
\"\"\"
{resume_text[:12000]}
\"\"\"

Candidate known skills: {skills}

Target job:
Title: {job_title}
Company: {company}
Description:
\"\"\"
{job_description[:8000]}
\"\"\"

Deterministic ATS score so far: {ats_score:.1f}/100
Missing keywords already detected: {missing}

Produce JSON with this exact shape:
{{
  "ats_score": <number 0-100, refine the score based on narrative fit>,
  "ats_breakdown": {{
    "keyword_coverage": <0-100>,
    "skills_alignment": <0-100>,
    "role_title_fit": <0-100>,
    "experience_signals": <0-100>,
    "formatting_readiness": <0-100>
  }},
  "missing_keywords": [<strings prioritized for ATS>],
  "skill_recommendations": [
    {{"skill": <string>, "reason": <string>, "priority": "high"|"medium"|"low"}}
  ],
  "tailored_resume": <full rewritten resume text optimized for this job, plain text>,
  "cover_letter": <one-page cover letter tailored to company and role>,
  "improvement_tips": [<short actionable tips>]
}}
"""


def build_cover_letter_only_prompt(
    *,
    resume_text: str,
    job_title: str,
    company: str,
    job_description: str,
) -> str:
    return f"""{RESUME_OPTIMIZER_SYSTEM}

Write a professional cover letter for this Gulf job. Return JSON:
{{"cover_letter": <string>, "highlights": [<3 bullet highlights>]}}

Resume:
\"\"\"
{resume_text[:8000]}
\"\"\"

Job: {job_title} at {company}
Description:
\"\"\"
{job_description[:6000]}
\"\"\"
"""
