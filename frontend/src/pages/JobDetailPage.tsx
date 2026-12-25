import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, Bookmark, ExternalLink } from "lucide-react";
import { ErrorState, LoadingState } from "../components/StateBox";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest, formatDate, safeHttpUrl } from "../lib/api";
import type { Job } from "../lib/types";

export function JobDetailPage() {
  const [params] = useSearchParams();
  const jobId = params.get("id");
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) {
      setError("Missing job ID in URL.");
      setLoading(false);
      return;
    }
    setLoading(true);
    apiRequest<Job>(`/jobs/${encodeURIComponent(jobId)}`)
      .then((res) => {
        setJob(res);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Job not found."))
      .finally(() => setLoading(false));
  }, [jobId]);

  const handleSave = async () => {
    if (!user || !job) {
      showToast("Sign in to save jobs.", "info");
      navigate("/login");
      return;
    }
    try {
      const res = await apiRequest<{ message: string }>(`/jobs/${job.id}/save`, { method: "POST" });
      showToast(res.message || "Job saved.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Could not save job.", "error");
    }
  };

  if (loading) {
    return (
      <main className="container">
        <LoadingState message="Loading job details…" />
      </main>
    );
  }

  if (error || !job) {
    return (
      <main className="container">
        <p style={{ marginBottom: 16 }}>
          <Link to="/">← Back to all jobs</Link>
        </p>
        <ErrorState message={error || "Job not found."} />
      </main>
    );
  }

  const skills = (job.skills || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  const applyHref = safeHttpUrl(job.source_url);
  const paragraphs = (job.description || job.clean_description || "No description available.")
    .split(/\n{2,}/)
    .map((p) => p.trim())
    .filter(Boolean);

  return (
    <main className="container">
      <p style={{ marginBottom: 16 }}>
        <Link to="/" style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <ArrowLeft size={14} /> Back to all jobs
        </Link>
      </p>

      <article className="panel">
        <div className="job-card-head" style={{ marginBottom: 20 }}>
          <div>
            <h1 style={{ fontSize: 26, marginBottom: 8 }}>{job.title || "Untitled Role"}</h1>
            <div className="job-meta-row">
              <span style={{ color: "var(--text-primary)", fontWeight: 500 }}>{job.company || "Unknown Company"}</span>
              <span>•</span>
              <span>{job.location || "Location not specified"}</span>
              {job.salary && <><span>•</span><span className="job-salary">{job.salary}</span></>}
              {job.source && <><span>•</span><span>{job.source}</span></>}
              <span>•</span>
              <span className="mono">{formatDate(job.created_at)}</span>
            </div>
          </div>
          <div className="pills-row">
            <span className="score-pill">
              <span className="score-dot" aria-hidden="true" />
              {Math.max(0, Math.min(100, job.score ?? 0))}% Match
            </span>
            {job.category && <span className="pill subtle-meta">{job.category}</span>}
            {job.job_type && <span className="pill">{job.job_type}</span>}
            {job.is_remote && <span className="pill">Remote</span>}
          </div>
        </div>

        {job.summary && (
          <section style={{ marginBottom: 20 }}>
            <h2 style={{ fontSize: 12, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--text-muted)", marginBottom: 8 }}>
              Summary
            </h2>
            <p className="muted">{job.summary}</p>
          </section>
        )}

        {skills.length > 0 && (
          <section style={{ marginBottom: 20 }}>
            <h2 style={{ fontSize: 12, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--text-muted)", marginBottom: 8 }}>
              Detected Skills
            </h2>
            <div className="badges">
              {skills.map((skill) => (
                <span key={skill} className="badge">
                  {skill}
                </span>
              ))}
            </div>
          </section>
        )}

        <section style={{ marginBottom: 24 }}>
          <h2 style={{ fontSize: 12, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--text-muted)", marginBottom: 8 }}>
            Full Description
          </h2>
          <div style={{ color: "var(--text-secondary)", fontSize: 14 }}>
            {paragraphs.map((p, idx) => (
              <p key={idx} style={{ marginBottom: 12 }}>
                {p}
              </p>
            ))}
          </div>
        </section>

        <div className="job-actions">
          {applyHref && (
            <a
              className="btn btn-platinum"
              href={applyHref}
              target="_blank"
              rel="noopener noreferrer"
              onClick={() => {
                if (user) {
                  apiRequest(`/jobs/${job.id}/apply`, { method: "POST" }).catch(() => {});
                }
              }}
            >
              Apply on {job.source || "Source"} <ExternalLink size={14} />
            </a>
          )}
          <button type="button" className="btn" onClick={() => void handleSave()}>
            <Bookmark size={14} /> Save job
          </button>
          <Link to="/" className="btn">
            Back to jobs
          </Link>
        </div>
      </article>
    </main>
  );
}
