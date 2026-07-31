import type { Job } from "../types";

interface Props {
  job: Job;
  onSave?: () => void;
  onApply?: () => void;
  busy?: boolean;
}

function salaryLabel(job: Job) {
  if (job.salary_raw) return job.salary_raw;
  if (job.salary_min || job.salary_max) {
    const cur = job.salary_currency || "";
    return `${cur} ${job.salary_min ?? "—"} – ${job.salary_max ?? "—"}`.trim();
  }
  return "Salary not listed";
}

export function JobRow({ job, onSave, onApply, busy }: Props) {
  const score = job.match_score ?? 0;
  return (
    <article className="job-row">
      <div>
        <h3>{job.title}</h3>
        <div className="meta">
          <span>{job.company?.name || "Unknown company"}</span>
          <span>{[job.city, job.country].filter(Boolean).join(", ") || "GCC"}</span>
          <span>{salaryLabel(job)}</span>
          <span>{job.source}</span>
          {job.application_status ? <span>Status: {job.application_status}</span> : null}
        </div>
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
            <button className="btn small" disabled={busy} onClick={onApply}>
              Mark applied
            </button>
          ) : null}
          {job.source_url ? (
            <a className="btn accent small" href={job.source_url} target="_blank" rel="noreferrer">
              Open
            </a>
          ) : null}
        </div>
      </div>
    </article>
  );
}
