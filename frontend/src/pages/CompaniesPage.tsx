import { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Company } from "../types";

const COUNTRIES = ["", "UAE", "Saudi Arabia", "Qatar", "Oman", "Bahrain", "Kuwait"];

export function CompaniesPage() {
  const [items, setItems] = useState<Company[]>([]);
  const [country, setCountry] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function load(nextCountry = country) {
    setError(null);
    try {
      const data = await api.listCompanies(nextCountry || undefined);
      setItems(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load companies");
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Recruiter companies</h1>
          <p>Employers currently hiring Observability / SRE talent in the Gulf.</p>
        </div>
      </div>
      <div className="filters">
        <select
          value={country}
          onChange={(e) => {
            setCountry(e.target.value);
            void load(e.target.value);
          }}
        >
          <option value="">All countries</option>
          {COUNTRIES.filter(Boolean).map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </div>
      <section className="panel company-list">
        {error ? <div className="error">{error}</div> : null}
        {items.map((company) => (
          <div className="company-item" key={company.id}>
            <div>
              <strong>{company.name}</strong>
              <div className="muted">
                {[company.city, company.country].filter(Boolean).join(", ") || "GCC"}
              </div>
            </div>
            <div>
              <strong>{company.open_jobs}</strong>
              <div className="muted">open roles</div>
            </div>
          </div>
        ))}
        {!error && items.length === 0 ? <div className="empty">No companies yet.</div> : null}
      </section>
    </>
  );
}
