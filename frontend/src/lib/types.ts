export type Role = "user" | "admin";

export interface User {
  id: number;
  name: string;
  email: string;
  role: Role;
  skills: string;
  preferences?: string | null;
  applications?: number;
  saved_count?: number;
  clicks?: number;
}

export interface Job {
  id: number;
  title: string | null;
  company: string | null;
  location: string | null;
  salary: string | null;
  source: string | null;
  job_type: string | null;
  is_remote: boolean;
  summary: string | null;
  category: string | null;
  image_url: string | null;
  source_url: string | null;
  skills: string | null;
  description?: string | null;
  clean_description?: string | null;
  created_at: string;
  status: string | null;
  score: number;
  is_duplicate: boolean;
}

export interface JobSearchResponse {
  items: Job[];
  total: number;
  limit: number;
  offset: number;
}

export interface ActivityItem {
  id: number;
  job_id: number;
  job_title: string;
  company: string;
  action: "click" | "save" | "apply" | string;
  created_at: string | null;
}

export interface JobGuiderResponse {
  domain: { name: string; confidence: number };
  recommended_job_count: number;
  missing_skills: string[];
  summary: {
    headline: string;
    strongest_skills: string[];
    missing_skills: string[];
    action: string;
    full_summary: string;
  };
  meta: {
    provider: string;
    prompt_version: string;
    latency_ms: number;
    used_fallback: boolean;
    guardrail_triggered: boolean;
    cited_job_ids: number[];
  };
}

export interface AdminAnalyticsResponse {
  processing: { total: number; success: number; rate: number };
  user_activity: Array<{ action: string; count: number }>;
  insights: string[];
}
