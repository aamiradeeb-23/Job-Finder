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
  careers: "Company careers",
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

export function JobRow({ job, onSave, onApply, busy }: Props) {
  const score = job.match_score ?? 0;
  const sourceLabel = SOURCE_LABELS[job.source] || job.source;
  const applyUrl = isHttpUrl(job.source_url) ? job.source_url : null;

  return (
    <article className="job-row">
      <div>
        <div className="job-title-row">
          <h3>{job.title}</h3>
          <span className="source-badge" title={`Sourced from ${sourceLabel}`}>
            {sourceLabel}
          </span>
        </div>
        <div className="meta">
          <span>{job.company?.name || "Unknown company"}</span>
          <span>{[job.city, job.country].filter(Boolean).join(", ") || "GCC"}</span>
          <span>{salaryLabel(job)}</span>
          {job.application_status ? <span>Status: {job.application_status}</span> : null}
        </div>
        {applyUrl ? (
          <div className="source-link-row">
            <span className="muted">Source link</span>
            <a href={applyUrl} target="_blank" rel="noreferrer" className="source-url">
              {applyUrl}
            </a>
          </div>
        ) : (
          <div className="source-link-row muted">No external apply link for this listing yet</div>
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
          {applyUrl ? (
            <a className="btn accent small" href={applyUrl} target="_blank" rel="noreferrer">
              Apply on {sourceLabel}
            </a>
          ) : (
            <button className="btn ghost small" disabled title="No http(s) source URL">
              Link unavailable
            </button>
          )}
        </div>
      </div>
    </article>
  );
}
