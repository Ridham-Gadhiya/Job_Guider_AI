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
  experience_level?: string | null;
  experience_min_years?: number | null;
  experience_max_years?: number | null;
  match_pct?: number;
  matched_skills?: string[];
  missing_skills?: string[];
  missing_count?: number;
  experience_fit?: "match" | "stretch" | "overqualified" | "unknown";
  match_breakdown?: MatchBreakdown;
}

export interface MatchBreakdown {
  skill_score: number;
  semantic_score: number;
  experience_score: number;
}

export interface ActionPlanProject {
  title: string;
  goal: string;
  deliverable: string;
  skills: string[];
}

export interface BulletRewrite {
  before: string;
  after: string;
  reason: string;
}

export interface JobActionPlan {
  id: number;
  job_id: number;
  match_pct: number;
  skill_gaps: string[];
  mini_project: ActionPlanProject;
  bullet_rewrites: BulletRewrite[];
  checklist_30d: string[];
  provider: string;
  used_fallback: boolean;
  prompt_version: string;
  cached: boolean;
  created_at: string | null;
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

export interface ResumeAudit {
  id: number;
  overall_score: number;
  strengths: string[];
  red_flags: string[];
  missing_skills: string[];
  quick_fixes: string[];
  provider: string;
  used_fallback: boolean;
  prompt_version: string;
  created_at: string | null;
}

export interface CandidateProfile {
  id: number;
  headline: string | null;
  filename: string | null;
  mime_type: string | null;
  years_experience: number | null;
  experience_level: string;
  target_roles: string[];
  skills: string[];
  experience_bullets: string[];
  links: Record<string, string>;
  latest_audit: ResumeAudit | null;
  updated_at: string | null;
}

export interface ResumeUploadResponse {
  message: string;
  profile: CandidateProfile;
  audit: ResumeAudit;
}
