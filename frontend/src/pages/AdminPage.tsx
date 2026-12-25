import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ErrorState, LoadingState } from "../components/StateBox";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";
import type { AdminAnalyticsResponse, Job } from "../lib/types";

interface AdminJobsResponse {
  jobs: Job[];
}

export function AdminPage() {
  const { user, loading: authLoading } = useAuth();
  const { showToast } = useToast();

  const [analytics, setAnalytics] = useState<AdminAnalyticsResponse | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [sourceUrl, setSourceUrl] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const [stats, list] = await Promise.all([
        apiRequest<AdminAnalyticsResponse>("/admin/analytics"),
        apiRequest<AdminJobsResponse>("/admin/jobs?limit=50"),
      ]);
      setAnalytics(stats);
      setJobs(list.jobs);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin console.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!authLoading && user?.role === "admin") {
      void refresh();
    } else if (!authLoading) {
      setLoading(false);
    }
  }, [authLoading, user, refresh]);

  if (authLoading || loading) {
    return (
      <main className="container">
        <LoadingState message="Loading admin console…" />
      </main>
    );
  }

  if (!user || user.role !== "admin") {
    return (
      <main className="container">
        <ErrorState message="Admin access is required to view this page." />
      </main>
    );
  }

  if (error) {
    return (
      <main className="container">
        <ErrorState message={error} />
      </main>
    );
  }

  const totalActivity = (analytics?.user_activity || []).reduce((acc, item) => acc + item.count, 0);

  const handleIngest = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/admin/jobs", {
        method: "POST",
        body: JSON.stringify({ source_url: sourceUrl.trim() }),
      });
      setSourceUrl("");
      showToast("Job queued for scraping & processing.", "success");
      await refresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Could not queue job.", "error");
    }
  };

  const handleRetry = async (jobId: number) => {
    try {
      await apiRequest(`/admin/jobs/${jobId}/retry`, { method: "POST" });
      showToast("Reprocessing queued.", "info");
      await refresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Retry failed.", "error");
    }
  };

  const handleDelete = async (jobId: number) => {
    if (!window.confirm("Delete this job permanently?")) return;
    try {
      await apiRequest(`/admin/jobs/${jobId}`, { method: "DELETE" });
      showToast("Job deleted.", "success");
      await refresh();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Delete failed.", "error");
    }
  };

  return (
    <main className="container">
      <section className="page-header" style={{ paddingTop: 12 }}>
        <h1 style={{ fontSize: "1.625rem" }}>Ingestion &amp; Analytics Console</h1>
        <p>Monitor scraper processing runs, manage listings, and inspect platform activity.</p>
      </section>

      <section className="stat-grid" style={{ marginBottom: 20 }}>
        <div className="panel stat-card">
          <div className="stat-label">Processing Runs</div>
          <div className="stat-value">{analytics?.processing.total ?? 0}</div>
        </div>
        <div className="panel stat-card">
          <div className="stat-label">Success Rate</div>
          <div className="stat-value">{analytics?.processing.rate ?? 0}%</div>
        </div>
        <div className="panel stat-card">
          <div className="stat-label">User Activity Events</div>
          <div className="stat-value">{totalActivity}</div>
        </div>
      </section>

      {analytics && analytics.insights.length > 0 && (
        <div className="pills-row" style={{ marginBottom: 20 }}>
          {analytics.insights.map((line) => (
            <span key={line} className="pill matched">{line}</span>
          ))}
        </div>
      )}

      <section className="panel" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: 15, marginBottom: 10 }}>Ingest Job URL</h2>
        <form onSubmit={handleIngest} style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <input
            className="input"
            type="url"
            required
            placeholder="https://www.linkedin.com/jobs/view/..."
            style={{ flex: 1, minWidth: 260 }}
            value={sourceUrl}
            onChange={(e) => setSourceUrl(e.target.value)}
          />
          <button type="submit" className="btn btn-platinum">Queue Job</button>
        </form>
        <p className="subtle" style={{ fontSize: 12, marginTop: 8 }}>
          SSRF-protected allowlist: linkedin.com, indeed.com, naukri.com
        </p>
      </section>

      <section className="panel table-wrap">
        <h2 style={{ fontSize: 15, marginBottom: 12 }}>All Jobs</h2>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Title</th>
              <th>Company</th>
              <th>Source</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {jobs.length === 0 ? (
              <tr>
                <td colSpan={6} className="muted">No jobs in database yet.</td>
              </tr>
            ) : (
              jobs.map((job) => (
                <tr key={job.id}>
                  <td className="mono">{job.id}</td>
                  <td>{job.title || job.source_url}</td>
                  <td>{job.company || "—"}</td>
                  <td>{job.source || "—"}</td>
                  <td>
                    <span
                      className={
                        job.status === "completed"
                          ? "score-pill"
                          : "pill"
                      }
                    >
                      {job.status === "failed" && <span className="gap-dot" style={{ background: "var(--danger)" }} aria-hidden="true" />}
                      {job.status !== "completed" && job.status !== "failed" && <span className="gap-dot" aria-hidden="true" />}
                      {job.status === "completed" && <span className="score-dot" aria-hidden="true" />}
                      {job.status}
                    </span>
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: 6 }}>
                      <button type="button" className="btn btn-sm" onClick={() => void handleRetry(job.id)}>
                        Retry
                      </button>
                      <button type="button" className="btn btn-danger btn-sm" onClick={() => void handleDelete(job.id)}>
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </section>
    </main>
  );
}
