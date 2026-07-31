import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

const links = [
  { to: "/", label: "Live Jobs" },
  { to: "/analytics", label: "Analytics" },
  { to: "/companies", label: "Recruiters" },
  { to: "/saved", label: "Saved" },
  { to: "/applied", label: "Applied" },
];

export function AppShell() {
  const { user, logout } = useAuth();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <strong>Gulf SRE Job Intelligence</strong>
          <span>Observability · SRE · Platform</span>
        </div>
        <nav className="nav">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.to === "/"}
              className={({ isActive }) => (isActive ? "active" : undefined)}
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div style={{ marginTop: "auto" }}>
          <div className="muted" style={{ color: "rgba(244,251,251,0.75)", fontSize: "0.85rem" }}>
            {user?.full_name || user?.email}
          </div>
          <button className="btn ghost" style={{ marginTop: "0.7rem", color: "#fff", borderColor: "rgba(255,255,255,0.25)" }} onClick={logout}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
