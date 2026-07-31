export type JobSource =
  | "bayt"
  | "naukrigulf"
  | "gulftalent"
  | "indeed"
  | "careers"
  | "manual";

export type ApplicationStatus =
  | "wishlist"
  | "applied"
  | "interviewing"
  | "offered"
  | "rejected"
  | "withdrawn";

export interface CompanyBrief {
  id: string;
  name: string;
  country?: string | null;
  city?: string | null;
  website?: string | null;
}

export interface Job {
  id: string;
  title: string;
  description: string;
  country?: string | null;
  city?: string | null;
  location?: string | null;
  salary_min?: number | null;
  salary_max?: number | null;
  salary_currency?: string | null;
  salary_raw?: string | null;
  source: JobSource;
  source_name?: string | null;
  source_url?: string | null;
  apply_url?: string | null;
  canonical_url?: string | null;
  canonical_source_url?: string | null;
  company_careers_url?: string | null;
  employment_type: string;
  posted_at?: string | null;
  posted_date?: string | null;
  visa_sponsorship?: boolean | null;
  is_active: boolean;
  created_at: string;
  company?: CompanyBrief | null;
  skills: string[];
  match_score?: number | null;
  application_status?: ApplicationStatus | null;
}

export interface JobListResponse {
  items: Job[];
  total: number;
  offset: number;
  limit: number;
}

export interface Company {
  id: string;
  name: string;
  country?: string | null;
  city?: string | null;
  website?: string | null;
  description?: string | null;
  open_jobs: number;
}

export interface Application {
  id: string;
  job_id: string;
  status: ApplicationStatus;
  notes?: string | null;
  applied_at?: string | null;
  created_at: string;
  job?: Job | null;
}

export interface AnalyticsOverview {
  total_jobs: number;
  active_jobs: number;
  total_companies: number;
  avg_match_score?: number | null;
  top_skills: { skill: string; count: number }[];
  hiring_by_country: { country: string; count: number }[];
  salary_by_country: {
    country: string;
    avg_salary: number;
    max_salary: number;
    currency?: string | null;
    job_count: number;
  }[];
  skill_gaps: { skill: string; demand: number; in_profile: boolean }[];
  hiring_trends: { period: string; count: number }[];
  top_companies: { name: string; country?: string; open_jobs: number }[];
}

export interface AuthUser {
  id: string;
  email: string;
  full_name?: string | null;
  is_active: boolean;
  is_superuser: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: AuthUser;
}
