import type {
  AnalyticsOverview,
  Application,
  ApplicationStatus,
  AuthUser,
  Company,
  Job,
  JobListResponse,
  TokenResponse,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  body: unknown;
  constructor(message: string, status: number, body: unknown) {
    super(message);
    this.status = status;
    this.body = body;
  }
}

function getToken(): string | null {
  return localStorage.getItem("gulf_sre_token");
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem("gulf_sre_token", token);
  else localStorage.removeItem("gulf_sre_token");
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let body: unknown = null;
    try {
      body = await res.json();
    } catch {
      body = await res.text();
    }
    const message =
      typeof body === "object" &&
      body &&
      "error" in body &&
      typeof (body as { error?: { message?: string } }).error?.message === "string"
        ? (body as { error: { message: string } }).error.message
        : `Request failed (${res.status})`;
    throw new ApiError(message, res.status, body);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  login(email: string, password: string) {
    return request<TokenResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },
  me() {
    return request<AuthUser>("/api/v1/auth/me");
  },
  listJobs(params: Record<string, string | number | undefined> = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs}` : "";
    return request<JobListResponse>(`/api/v1/jobs${suffix}`);
  },
  getJob(id: string) {
    return request<Job>(`/api/v1/jobs/${id}`);
  },
  listCompanies(country?: string) {
    const qs = country ? `?country=${encodeURIComponent(country)}` : "";
    return request<{ items: Company[]; total: number }>(`/api/v1/companies${qs}`);
  },
  listApplications(status?: ApplicationStatus) {
    const qs = status ? `?status=${status}` : "";
    return request<{ items: Application[]; total: number }>(`/api/v1/applications${qs}`);
  },
  upsertApplication(jobId: string, status: ApplicationStatus, notes?: string) {
    return request<Application>(`/api/v1/applications/${jobId}`, {
      method: "PUT",
      body: JSON.stringify({ status, notes }),
    });
  },
  deleteApplication(jobId: string) {
    return request<void>(`/api/v1/applications/${jobId}`, { method: "DELETE" });
  },
  analytics() {
    return request<AnalyticsOverview>("/api/v1/analytics/overview");
  },
};
