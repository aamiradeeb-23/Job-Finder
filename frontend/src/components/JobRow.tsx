import type { Job, JobSource } from "../types";

interface Props {
  job: Job;
  onSave?: () => void;
  onApply?: () => void;
  busy?: boolean;
}

const SOURCE_LABELS: Record<JobSource, string> = {
  bayt: "Bayt",
  naukrigulf: "Naukrigulf",
  gulftalent: "GulfTalent",
  indeed: "Indeed",
  careers: "Company Careers",
  manual: "Manual",
};

function salaryLabel(job: Job) {
  if (job.salary_raw) return job.salary_raw;
  if (job.salary_min || job.salary_max) {
    const cur = job.salary_currency || "";
    return `${cur} ${job.salary_min ?? "—"} – ${job.salary_max ?? "—"}`.trim();
  }
  return "Salary not listed";
}

function isHttpUrl(url: string | null | undefined): url is string {
  if (!url) return false;
  return /^https?:\/\//i.test(url);
}

function employmentLabel(value: string) {
  return value.replaceAll("_", " ");
}

export function JobRow({ job, onSave, onApply, busy }: Props) {
  const score = job.match_score ?? 0;
  const sourceLabel = job.source_name || SOURCE_LABELS[job.source] || job.source;
  const applyUrl =
    (isHttpUrl(job.canonical_source_url) && job.canonical_source_url) ||
    (isHttpUrl(job.source_url) && job.source_url) ||
    null;
  const careersUrl = isHttpUrl(job.company_careers_url) ? job.company_careers_url : null;
  const location = job.location || [job.city, job.country].filter(Boolean).join(", ") || "GCC";
  const posted = job.posted_date || job.posted_at;

  return (
    <article className="job-row">
      <div>
        <div className="job-title-row">
          <h3>{job.title}</h3>
          <span className="source-badge" title={`Sourced from ${sourceLabel}`}>
            {sourceLabel}
          </span>
          {job.visa_sponsorship === true ? (
            <span className="visa-badge yes">Visa sponsorship</span>
          ) : null}
          {job.visa_sponsorship === false ? (
            <span className="visa-badge no">No visa sponsorship</span>
          ) : null}
        </div>
        <div className="meta">
          <span>{job.company?.name || "Unknown company"}</span>
          <span>{location}</span>
          <span>{salaryLabel(job)}</span>
          <span>{employmentLabel(job.employment_type)}</span>
          {posted ? <span>Posted {posted}</span> : null}
          {job.application_status ? <span>Status: {job.application_status}</span> : null}
        </div>
        {applyUrl ? (
          <div className="source-link-row">
            <span className="muted">Original posting</span>
            <a href={applyUrl} target="_blank" rel="noreferrer" className="source-url">
              {applyUrl}
            </a>
          </div>
        ) : (
          <div className="source-link-row muted">No external apply link for this listing yet</div>
        )}
        {careersUrl && careersUrl !== applyUrl ? (
          <div className="source-link-row">
            <span className="muted">Company careers</span>
            <a href={careersUrl} target="_blank" rel="noreferrer" className="source-url">
              {careersUrl}
            </a>
          </div>
        ) : null}
        <div className="skills">
          {job.skills.slice(0, 6).map((skill) => (
            <span className="chip" key={skill}>
              {skill}
            </span>
          ))}
        </div>
      </div>
      <div className="match">
        <div className="score">{score.toFixed(0)}%</div>
        <div className="label">AI match</div>
        <div className="actions">
          {onSave ? (
            <button className="btn ghost small" disabled={busy} onClick={onSave}>
              Save
            </button>
          ) : null}
          {onApply ? (
            <button className="btn ghost small" disabled={busy} onClick={onApply}>
              Mark applied
            </button>
          ) : null}
          {applyUrl ? (
            <a
              className="btn accent small"
              href={applyUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              Apply Now
            </a>
          ) : (
            <button className="btn ghost small" disabled title="No http(s) source URL">
              Apply unavailable
            </button>
          )}
        </div>
      </div>
    </article>
  );
}
