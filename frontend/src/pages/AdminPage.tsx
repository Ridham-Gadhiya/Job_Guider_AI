import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { ErrorState, LoadingState } from "../components/StateBox";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest, formatDate } from "../lib/api";
import type { AdminAnalyticsResponse, Job } from "../lib/types";

interface AdminJobsResponse {
  jobs: Job[];
}

interface IngestionRun {
  id: number;
  trigger: string;
  status: string;
  inserted: number;
  skipped: number;
  duplicates_by_hash: number;
  duration_ms: number;
  started_at: string | null;
}

export function AdminPage() {
  const { user, loading: authLoading } = useAuth();
  const { showToast } = useToast();

  const [analytics, setAnalytics] = useState<AdminAnalyticsResponse | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [runs, setRuns] = useState<IngestionRun[]>([]);
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const [stats, list, runList] = await Promise.all([
        apiRequest<AdminAnalyticsResponse>("/admin/analytics"),
        apiRequest<AdminJobsResponse>("/admin/jobs?limit=50"),
        apiRequest<IngestionRun[]>("/admin/ingestion/runs?limit=15"),
      ]);
      setAnalytics(stats);
      setJobs(list.jobs);
      setRuns(runList);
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

  const handleTriggerIngestion = async () => {
    setRunning(true);
    try {
      await apiRequest("/admin/ingestion/run", { method: "POST" });
      showToast("Ingestion pipeline queued in background.", "success");
      window.setTimeout(() => void refresh(), 2500);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Could not trigger ingestion.", "error");
    } finally {
      setRunning(false);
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
      <section className="page-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 16, flexWrap: "wrap" }}>
        <div>
          <h1 style={{ fontSize: "1.625rem" }}>Ingestion &amp; Analytics Console</h1>
          <p>Monitor scheduled public API ingestion runs, inspect duplicates, and manage listings.</p>
        </div>
        <button
          type="button"
          className="btn btn-platinum"
          disabled={running}
          onClick={() => void handleTriggerIngestion()}
        >
          <RefreshCw size={14} className={running ? "spin-icon" : ""} />
          {running ? "Queueing…" : "Run Ingestion Now"}
        </button>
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

      <section className="panel table-wrap" style={{ marginBottom: 20 }}>
        <h2 style={{ fontSize: "0.95rem", marginBottom: 12 }}>Recent Ingestion Runs</h2>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Trigger</th>
              <th>Status</th>
              <th>Inserted</th>
              <th>Skipped</th>
              <th>Hash Dupes</th>
              <th>Duration</th>
              <th>Started</th>
            </tr>
          </thead>
          <tbody>
            {runs.length === 0 ? (
              <tr>
                <td colSpan={8} className="muted">No ingestion runs recorded yet.</td>
              </tr>
            ) : (
              runs.map((r) => (
                <tr key={r.id}>
                  <td className="mono">{r.id}</td>
                  <td><span className="pill">{r.trigger}</span></td>
                  <td>
                    <span className={r.status === "ok" ? "score-pill" : "pill"}>
                      {r.status === "ok" && <span className="score-dot" aria-hidden="true" />}
                      {r.status}
                    </span>
                  </td>
                  <td className="mono">{r.inserted}</td>
                  <td className="mono">{r.skipped}</td>
                  <td className="mono">{r.duplicates_by_hash}</td>
                  <td className="mono">{r.duration_ms}ms</td>
                  <td className="subtle mono">{formatDate(r.started_at)}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </section>

      <section className="panel table-wrap">
        <h2 style={{ fontSize: "0.95rem", marginBottom: 12 }}>Indexed Jobs ({jobs.length})</h2>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Title</th>
              <th>Company</th>
              <th>Source</th>
              <th>Level</th>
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
                  <td><span className="pill">{job.experience_level || "unknown"}</span></td>
                  <td>
                    <button type="button" className="btn btn-danger btn-sm" onClick={() => void handleDelete(job.id)}>
                      Delete
                    </button>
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
