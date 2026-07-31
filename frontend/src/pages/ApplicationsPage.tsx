import { useEffect, useState } from "react";
import { JobRow } from "../components/JobRow";
import { api } from "../services/api";
import type { Application, ApplicationStatus } from "../types";

export function ApplicationsPage({ status }: { status: ApplicationStatus }) {
  const [items, setItems] = useState<Application[]>([]);
  const [error, setError] = useState<string | null>(null);
  const title = status === "wishlist" ? "Saved jobs" : "Applied jobs";

  useEffect(() => {
    api
      .listApplications(status)
      .then((data) => setItems(data.items))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed"));
  }, [status]);

  return (
    <>
      <div className="topbar">
        <div>
          <h1>{title}</h1>
          <p>
            {status === "wishlist"
              ? "Wishlist roles you want to tailor and apply to."
              : "Track applications already submitted."}
          </p>
        </div>
      </div>
      <section className="panel jobs">
        {error ? <div className="error">{error}</div> : null}
        {items.map((app) =>
          app.job ? <JobRow key={app.id} job={app.job} /> : null,
        )}
        {!error && items.length === 0 ? <div className="empty">Nothing here yet.</div> : null}
      </section>
    </>
  );
}
