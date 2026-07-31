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
  const applyUrl = isHttpUrl(job.apply_url) ? job.apply_url : null;
  const location = job.location || [job.city, job.country].filter(Boolean).join(", ") || "GCC";
  const posted = job.posted_date || job.posted_at;

  function openApplication() {
    const url = job.apply_url;
    if (!isHttpUrl(url)) return;
    window.open(url, "_blank", "noopener,noreferrer");
  }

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
            <span className="muted">Apply URL</span>
            <span className="source-url">{applyUrl}</span>
          </div>
        ) : (
          <div className="source-link-row muted">No application link available</div>
        )}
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
          <button
            type="button"
            className={applyUrl ? "btn accent small" : "btn ghost small"}
            disabled={!applyUrl || busy}
            title={applyUrl ? `Open ${sourceLabel} posting` : "No application link available"}
            onClick={openApplication}
          >
            {applyUrl ? "Open" : "No application link available"}
          </button>
        </div>
      </div>
    </article>
  );
}
