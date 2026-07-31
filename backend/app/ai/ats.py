"""Deterministic ATS scoring and keyword gap analysis."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from app.utils.normalize import normalize_name

# High-signal SRE / Observability vocabulary for Gulf ATS systems
DEFAULT_KEYWORD_BANK = [
    "observability",
    "dynatrace",
    "splunk",
    "appdynamics",
    "grafana",
    "prometheus",
    "opentelemetry",
    "otel",
    "kubernetes",
    "k8s",
    "helm",
    "terraform",
    "ansible",
    "aws",
    "azure",
    "gcp",
    "linux",
    "python",
    "bash",
    "sre",
    "site reliability",
    "incident management",
    "on-call",
    "sla",
    "slo",
    "sli",
    "monitoring",
    "alerting",
    "logging",
    "apm",
    "ci/cd",
    "jenkins",
    "gitlab",
    "docker",
    "elasticsearch",
    "kafka",
    "datadog",
    "new relic",
    "production support",
    "root cause analysis",
    "rca",
    "runbooks",
    "chaos engineering",
]

STOPWORDS = {
    "and",
    "the",
    "for",
    "with",
    "you",
    "your",
    "our",
    "will",
    "are",
    "is",
    "to",
    "of",
    "in",
    "a",
    "an",
    "on",
    "as",
    "be",
    "or",
    "by",
    "at",
    "from",
    "this",
    "that",
    "we",
    "have",
    "has",
    "job",
    "role",
    "experience",
    "years",
    "work",
    "working",
    "team",
    "ability",
    "strong",
    "good",
    "etc",
}


@dataclass
class ATSResult:
    score: float
    matched_keywords: list[str] = field(default_factory=list)
    missing_keywords: list[str] = field(default_factory=list)
    job_keywords: list[str] = field(default_factory=list)
    breakdown: dict[str, float] = field(default_factory=dict)


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9][a-z0-9+.#/-]{1,}", text.lower())
    return {t for t in tokens if t not in STOPWORDS and len(t) > 1}


def extract_job_keywords(job_description: str, *, limit: int = 40) -> list[str]:
    """Extract ranked keywords from a job description using bank + frequency."""
    text = job_description.lower()
    found: list[str] = []
    for kw in DEFAULT_KEYWORD_BANK:
        if kw in text:
            found.append(kw)

    # Add frequent multi-signal tokens not already covered
    tokens = [
        t
        for t in re.findall(r"[a-z][a-z0-9+.#-]{2,}", text)
        if t not in STOPWORDS and len(t) > 2
    ]
    counts = Counter(tokens)
    for token, _ in counts.most_common(30):
        if token not in found and token not in {"experience", "required", "preferred"}:
            found.append(token)
        if len(found) >= limit:
            break
    return found[:limit]


def score_ats(
    *,
    resume_text: str,
    job_title: str,
    job_description: str,
    profile_skills: list[str] | None = None,
) -> ATSResult:
    """
    Compute a transparent ATS-style score.

    Weights:
      45% keyword coverage
      25% skills alignment
      15% title fit
      10% experience signals
      5% formatting readiness
    """
    profile_skills = profile_skills or []
    resume_l = resume_text.lower()
    job_keywords = extract_job_keywords(job_description)
    matched = [kw for kw in job_keywords if kw in resume_l]
    missing = [kw for kw in job_keywords if kw not in resume_l]

    keyword_coverage = (len(matched) / len(job_keywords) * 100) if job_keywords else 50.0

    skill_hits = 0
    for skill in profile_skills:
        if normalize_name(skill) and normalize_name(skill) in normalize_name(resume_text + " " + job_description):
            # present in resume
            if normalize_name(skill) in normalize_name(resume_text) or skill.lower() in resume_l:
                skill_hits += 1
    # skills mentioned in JD that candidate has
    jd_l = job_description.lower()
    relevant_skills = [s for s in profile_skills if s.lower() in jd_l or any(
        part in jd_l for part in normalize_name(s).split() if len(part) > 3
    )]
    skills_alignment = (
        (skill_hits / max(len(relevant_skills), 1) * 100) if relevant_skills else keyword_coverage
    )
    skills_alignment = min(skills_alignment, 100.0)

    title_tokens = _tokenize(job_title)
    resume_tokens = _tokenize(resume_text)
    title_fit = (
        len(title_tokens & resume_tokens) / len(title_tokens) * 100 if title_tokens else 50.0
    )

    experience_signals = 0.0
    for signal in ("year", "years", "led", "owned", "production", "incident", "sre", "observability"):
        if signal in resume_l:
            experience_signals += 12.5
    experience_signals = min(experience_signals, 100.0)

    formatting_readiness = 100.0
    if len(resume_text) < 400:
        formatting_readiness -= 30
    if resume_text.count("\n") < 5:
        formatting_readiness -= 20
    if "@" not in resume_text and "email" not in resume_l:
        formatting_readiness -= 10
    formatting_readiness = max(formatting_readiness, 0.0)

    breakdown = {
        "keyword_coverage": round(keyword_coverage, 1),
        "skills_alignment": round(skills_alignment, 1),
        "role_title_fit": round(title_fit, 1),
        "experience_signals": round(experience_signals, 1),
        "formatting_readiness": round(formatting_readiness, 1),
    }
    score = (
        0.45 * keyword_coverage
        + 0.25 * skills_alignment
        + 0.15 * title_fit
        + 0.10 * experience_signals
        + 0.05 * formatting_readiness
    )
    # Prioritize missing bank keywords first
    missing_sorted = sorted(
        missing,
        key=lambda k: (0 if k in DEFAULT_KEYWORD_BANK else 1, k),
    )
    return ATSResult(
        score=round(min(max(score, 0.0), 100.0), 1),
        matched_keywords=matched[:30],
        missing_keywords=missing_sorted[:25],
        job_keywords=job_keywords,
        breakdown=breakdown,
    )


def recommend_skills(
    *,
    missing_keywords: list[str],
    profile_skills: list[str],
    limit: int = 10,
) -> list[dict[str, str]]:
    """Map missing keywords to actionable skill recommendations."""
    owned = {normalize_name(s) for s in profile_skills}
    recs: list[dict[str, str]] = []
    for kw in missing_keywords:
        if normalize_name(kw) in owned:
            continue
        priority = "high" if kw in DEFAULT_KEYWORD_BANK else "medium"
        recs.append(
            {
                "skill": kw.title() if len(kw) > 3 else kw.upper(),
                "reason": f"Appears in the job description and is missing from your resume ({priority} ATS impact).",
                "priority": priority,
            }
        )
        if len(recs) >= limit:
            break
    return recs
