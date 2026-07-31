import { useEffect, useState } from "react";
import { JobRow } from "../components/JobRow";
import { api } from "../services/api";
import type { Job } from "../types";

const COUNTRIES = ["", "UAE", "Saudi Arabia", "Qatar", "Oman", "Bahrain", "Kuwait"];

export function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [country, setCountry] = useState("");
  const [q, setQ] = useState("");
  const [minMatch, setMinMatch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listJobs({
        country: country || undefined,
        q: q || undefined,
        min_match: minMatch ? Number(minMatch) : undefined,
        limit: 50,
      });
      setJobs(data.items);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load jobs");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function save(jobId: string) {
    setBusyId(jobId);
    try {
      await api.upsertApplication(jobId, "wishlist");
      await load();
    } finally {
      setBusyId(null);
    }
  }

  async function apply(jobId: string) {
    setBusyId(jobId);
    try {
      await api.upsertApplication(jobId, "applied");
      await load();
    } finally {
      setBusyId(null);
    }
  }

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Live jobs</h1>
          <p>{total} active Gulf roles ranked against your SRE profile.</p>
        </div>
        <button className="btn" onClick={() => void load()}>
          Refresh
        </button>
      </div>

      <div className="filters">
        <select value={country} onChange={(e) => setCountry(e.target.value)}>
          <option value="">All countries</option>
          {COUNTRIES.filter(Boolean).map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search title or description"
        />
        <input
          value={minMatch}
          onChange={(e) => setMinMatch(e.target.value)}
          placeholder="Min match %"
          type="number"
          min={0}
          max={100}
        />
        <button className="btn" onClick={() => void load()}>
          Apply filters
        </button>
      </div>

      <section className="panel jobs">
        {loading ? <div className="empty">Loading live jobs…</div> : null}
        {error ? <div className="error">{error}</div> : null}
        {!loading && !error && jobs.length === 0 ? (
          <div className="empty">No jobs yet. Run scrapers or seed data.</div>
        ) : null}
        {jobs.map((job) => (
          <JobRow
            key={job.id}
            job={job}
            busy={busyId === job.id}
            onSave={() => void save(job.id)}
            onApply={() => void apply(job.id)}
          />
        ))}
      </section>
    </>
  );
}
