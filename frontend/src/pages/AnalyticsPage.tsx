import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";
import type { AnalyticsOverview } from "../types";

export function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .analytics()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed"));
  }, []);

  if (error) return <div className="error">{error}</div>;
  if (!data) return <div className="empty">Loading analytics…</div>;

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Analytics</h1>
          <p>Hiring demand, salary bands, and skill gaps across the Gulf.</p>
        </div>
      </div>

      <div className="grid-stats">
        <div className="panel stat">
          <span>Active jobs</span>
          <strong>{data.active_jobs}</strong>
        </div>
        <div className="panel stat">
          <span>Companies</span>
          <strong>{data.total_companies}</strong>
        </div>
        <div className="panel stat">
          <span>Avg match</span>
          <strong>{data.avg_match_score?.toFixed(0) ?? "—"}%</strong>
        </div>
        <div className="panel stat">
          <span>Top market</span>
          <strong>{data.hiring_by_country[0]?.country ?? "—"}</strong>
        </div>
      </div>

      <div className="charts">
        <section className="panel">
          <h2 className="chart-title">Salary by country</h2>
          <div style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={data.salary_by_country}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(16,42,51,0.12)" />
                <XAxis dataKey="country" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="avg_salary" fill="#0a6b6b" name="Avg salary" radius={[8, 8, 0, 0]} />
                <Bar dataKey="max_salary" fill="#d97706" name="Max salary" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="panel">
          <h2 className="chart-title">Hiring trends</h2>
          <div style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <LineChart data={data.hiring_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(16,42,51,0.12)" />
                <XAxis dataKey="period" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Line type="monotone" dataKey="count" stroke="#074747" strokeWidth={3} dot />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      <div className="two-col" style={{ marginTop: "1rem" }}>
        <section className="panel">
          <h2 className="chart-title">Most hiring countries</h2>
          <div className="company-list">
            {data.hiring_by_country.map((row) => (
              <div className="company-item" key={row.country}>
                <span>{row.country}</span>
                <strong>{row.count}</strong>
              </div>
            ))}
            {data.hiring_by_country.length === 0 ? <div className="empty">No country data yet.</div> : null}
          </div>
        </section>

        <section className="panel">
          <h2 className="chart-title">Skill gap</h2>
          <div className="gap-list">
            {data.skill_gaps.map((gap) => (
              <div className="gap-item" key={gap.skill}>
                <div>
                  <strong>{gap.skill}</strong>
                  <div className="muted">{gap.in_profile ? "In your profile" : "Missing from profile"}</div>
                </div>
                <span>Demand {gap.demand}</span>
              </div>
            ))}
            {data.skill_gaps.length === 0 ? <div className="empty">No skill demand yet.</div> : null}
          </div>
        </section>
      </div>

      <section className="panel" style={{ marginTop: "1rem" }}>
        <h2 className="chart-title">Top skills in demand</h2>
        <div className="skills">
          {data.top_skills.map((s) => (
            <span className="chip" key={s.skill}>
              {s.skill} · {s.count}
            </span>
          ))}
        </div>
      </section>
    </>
  );
}
