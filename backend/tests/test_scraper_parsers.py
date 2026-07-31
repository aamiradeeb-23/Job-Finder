"""HTML parser unit tests for scrapers (no live network)."""

from __future__ import annotations

from app.scrapers.bayt import BaytScraper
from app.scrapers.careers import CareersScraper
from app.scrapers.gulftalent import GulfTalentScraper
from app.scrapers.indeed import IndeedScraper
from app.scrapers.naukrigulf import NaukrigulfScraper

BAYT_HTML = """
<html><body>
<article class="job" data-job-id="991122">
  <h2><a href="/en/uae/jobs/observability-engineer-991122/">Observability Engineer</a></h2>
  <div class="jb-company">Emirates NBD</div>
  <div class="jb-loc">Dubai</div>
  <div class="jb-salary">AED 25000 - 35000</div>
  <time>3 days ago</time>
</article>
</body></html>
"""

NAUKRI_HTML = """
<html><body>
<div class="srp-tuple" data-job-id="ng-55">
  <a href="/sre-jobs-in-dubai-jbid-55">Site Reliability Engineer</a>
  <div class="company-name">Careem</div>
  <div class="loc">UAE</div>
  <div class="salary">AED 20,000 - 30,000</div>
</div>
</body></html>
"""

GULF_HTML = """
<html><body>
<div class="job-item">
  <a class="job-title" href="/jobs/platform-engineer-7788">Platform Engineer</a>
  <div class="company-name">Qatar National Bank</div>
  <div class="location">Doha</div>
</div>
</body></html>
"""

INDEED_HTML = """
<html><body>
<div class="job_seen_beacon" data-jk="jk999">
  <h2><a class="jcs-JobTitle" href="/viewjob?jk=jk999">DevOps Engineer</a></h2>
  <span data-testid="company-name">stc</span>
  <div data-testid="text-location">Riyadh</div>
  <div class="salary-snippet-container">SAR 18000 - 22000</div>
</div>
</body></html>
"""

CAREERS_HTML = """
<html><body>
<a href="/jobs/sre-dubai">Site Reliability Engineer - Dubai</a>
<a href="/jobs/marketing">Marketing Manager</a>
<a href="/jobs/observability">Observability Engineer</a>
</body></html>
"""


def test_bayt_parse_listing() -> None:
    jobs = BaytScraper().parse_listing_html(BAYT_HTML)
    assert len(jobs) == 1
    assert jobs[0].title == "Observability Engineer"
    assert jobs[0].company == "Emirates NBD"
    assert jobs[0].country == "UAE"
    assert jobs[0].external_id == "991122"


def test_naukrigulf_parse_listing() -> None:
    jobs = NaukrigulfScraper().parse_listing_html(NAUKRI_HTML)
    assert len(jobs) == 1
    assert "Reliability" in jobs[0].title
    assert jobs[0].country == "UAE"


def test_gulftalent_parse_listing() -> None:
    jobs = GulfTalentScraper().parse_listing_html(GULF_HTML)
    assert len(jobs) == 1
    assert jobs[0].country == "Qatar"


def test_indeed_parse_listing() -> None:
    jobs = IndeedScraper().parse_listing_html(
        INDEED_HTML, page_url="https://sa.indeed.com/jobs?q=sre"
    )
    assert len(jobs) == 1
    assert jobs[0].external_id == "jk999"
    assert jobs[0].country == "Saudi Arabia"


def test_careers_filters_role_hints() -> None:
    jobs = CareersScraper().parse_listing_html(
        CAREERS_HTML,
        company="ADNOC",
        country="UAE",
        page_url="https://jobs.adnoc.ae/",
    )
    titles = {j.title for j in jobs}
    assert "Marketing Manager" not in titles
    assert any("Reliability" in t or "Observability" in t for t in titles)
