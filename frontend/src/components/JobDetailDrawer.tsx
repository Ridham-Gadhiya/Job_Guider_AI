import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowUpRight, Bookmark, Check, RefreshCw, Sparkles, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiRequest, formatDate, safeHttpUrl } from "../lib/api";
import type { Job, JobActionPlan } from "../lib/types";

interface JobDetailDrawerProps {
  job: Job | null;
  userSkills: Set<string>;
  onClose: () => void;
  onSave: (jobId: number) => void;
  onApply: (jobId: number) => void;
}

export function JobDetailDrawer({
  job,
  userSkills,
  onClose,
  onSave,
  onApply,
}: JobDetailDrawerProps) {
  const { user } = useAuth();
  const [fullJob, setFullJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(false);
  const [actionPlan, setActionPlan] = useState<JobActionPlan | null>(null);
  const [planLoading, setPlanLoading] = useState(false);
  const [planError, setPlanError] = useState<string | null>(null);

  useEffect(() => {
    if (!job) {
      setFullJob(null);
      setActionPlan(null);
      setPlanError(null);
      return;
    }
    setFullJob(job);
    setActionPlan(null);
    setPlanError(null);
    setLoading(true);
    apiRequest<Job>(`/jobs/${job.id}`)
      .then(setFullJob)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [job]);

  const loadActionPlan = async (refresh = false) => {
    if (!job || !user) return;
    setPlanLoading(true);
    setPlanError(null);
    try {
      const url = `/jobs/${job.id}/action-plan${refresh ? "?refresh=true" : ""}`;
      const data = await apiRequest<JobActionPlan>(url);
      setActionPlan(data);
    } catch (err) {
      setPlanError(err instanceof Error ? err.message : "Could not generate action plan.");
    } finally {
      setPlanLoading(false);
    }
  };

  useEffect(() => {
    if (!job) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [job, onClose]);

  const active = fullJob || job;
  const allSkills = (active?.skills || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  const matchedSkills = allSkills.filter((s) => userSkills.has(s.toLowerCase()));
  const missingSkills = allSkills.filter((s) => !userSkills.has(s.toLowerCase()));
  const applyHref = safeHttpUrl(active?.source_url);
  const paragraphs = (active?.description || active?.clean_description || "No description available.")
    .split(/\n{2,}/)
    .map((p) => p.trim())
    .filter(Boolean);

  return (
    <AnimatePresence>
      {job && active && (
        <>
          <motion.div
            className="drawer-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            onClick={onClose}
          />
          <motion.aside
            className="drawer-panel"
            role="dialog"
            aria-modal="true"
            aria-label={active.title || "Job details"}
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 360, damping: 36 }}
          >
            <div className="drawer-header">
              <div style={{ minWidth: 0 }}>
                <div className="pills-row" style={{ marginBottom: 8 }}>
                  <span className="score-pill">
                    <span className="score-dot" aria-hidden="true" />
                    {Math.max(0, Math.min(100, active.match_pct ?? active.score ?? 0))}% Match
                  </span>
                  {active.category && <span className="pill subtle-meta">{active.category}</span>}
                  {active.job_type && <span className="pill">{active.job_type}</span>}
                  {active.is_remote && <span className="pill">Remote</span>}
                </div>
                <h2 style={{ fontSize: "1.35rem", fontWeight: 700, lineHeight: 1.25 }}>
                  {active.title || "Untitled Role"}
                </h2>
                <div className="job-meta-row">
                  <span style={{ color: "var(--text-primary)", fontWeight: 500 }}>
                    {active.company || "Unknown Company"}
                  </span>
                  <span>•</span>
                  <span>{active.location || "Location unspecified"}</span>
                  {active.salary && (
                    <>
                      <span>•</span>
                      <span className="job-salary">{active.salary}</span>
                    </>
                  )}
                </div>
              </div>
              <button
                type="button"
                className="btn btn-icon"
                onClick={onClose}
                aria-label="Close drawer"
              >
                <X size={16} />
              </button>
            </div>

            <div className="drawer-body">
              {userSkills.size > 0 && allSkills.length > 0 && (
                <section className="panel" style={{ padding: 14 }}>
                  <div className="drawer-section-title">AI Fit Breakdown</div>
                  <p className="muted" style={{ fontSize: "0.82rem", marginBottom: 12 }}>
                    You match{" "}
                    <strong style={{ color: "var(--emerald)" }} className="mono">
                      {matchedSkills.length}/{allSkills.length}
                    </strong>{" "}
                    detected technical requirements for this role.
                  </p>
                  <div className="pills-row">
                    {matchedSkills.map((s) => (
                      <span key={s} className="pill matched">
                        <Check size={11} /> {s}
                      </span>
                    ))}
                    {missingSkills.map((s) => (
                      <span key={s} className="pill missing">
                        <span className="gap-dot" aria-hidden="true" /> {s}
                      </span>
                    ))}
                  </div>
                </section>
              )}

              {user && (
                <section className="panel action-plan-panel">
                  <div className="action-plan-head">
                    <div>
                      <div className="drawer-section-title" style={{ marginBottom: 2 }}>
                        <Sparkles size={13} style={{ marginRight: 6, verticalAlign: "-2px" }} aria-hidden="true" />
                        What to Do Next
                      </div>
                      <p className="muted" style={{ fontSize: "0.78rem" }}>
                        Tailored mini-project, resume bullet rewrites, and a 30-day plan for this role.
                      </p>
                    </div>
                    {actionPlan ? (
                      <button
                        type="button"
                        className="btn btn-sm"
                        disabled={planLoading}
                        onClick={() => void loadActionPlan(true)}
                      >
                        <RefreshCw size={12} className={planLoading ? "spin-icon" : ""} aria-hidden="true" />
                        Regenerate
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="btn btn-platinum btn-sm"
                        disabled={planLoading}
                        onClick={() => void loadActionPlan(false)}
                      >
                        {planLoading ? "Building…" : "Generate Plan"}
                      </button>
                    )}
                  </div>

                  {planError && (
                    <div className="form-error" role="alert" style={{ marginTop: 10, marginBottom: 0 }}>
                      {planError}
                    </div>
                  )}

                  {actionPlan && (
                    <div className="action-plan-body">
                      <div className="resume-meta-strip">
                        <span className="resume-meta-chip mono">
                          {actionPlan.match_pct}% Match
                        </span>
                        <span className="resume-meta-chip mono">
                          {actionPlan.provider}
                          {actionPlan.cached ? " · cached" : ""}
                          {actionPlan.used_fallback ? " · fallback" : ""}
                        </span>
                      </div>

                      {actionPlan.mini_project?.title && (
                        <div className="action-plan-block">
                          <div className="action-plan-label">Recommended Mini-Project</div>
                          <div style={{ fontWeight: 600, fontSize: "0.86rem", marginBottom: 4 }}>
                            {actionPlan.mini_project.title}
                          </div>
                          <p className="muted" style={{ fontSize: "0.8rem", marginBottom: 6 }}>
                            {actionPlan.mini_project.goal}
                          </p>
                          <p className="subtle" style={{ fontSize: "0.78rem" }}>
                            Deliverable: {actionPlan.mini_project.deliverable}
                          </p>
                        </div>
                      )}

                      {actionPlan.bullet_rewrites.length > 0 && (
                        <div className="action-plan-block">
                          <div className="action-plan-label">Resume Bullet Rewrites</div>
                          <div className="rewrite-list">
                            {actionPlan.bullet_rewrites.map((rw, idx) => (
                              <div key={idx} className="rewrite-item">
                                <div className="rewrite-before">Before: {rw.before}</div>
                                <div className="rewrite-after">After: {rw.after}</div>
                                <div className="subtle" style={{ fontSize: "0.74rem" }}>{rw.reason}</div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {actionPlan.checklist_30d.length > 0 && (
                        <div className="action-plan-block">
                          <div className="action-plan-label">30-Day Checklist</div>
                          <ul className="resume-list">
                            {actionPlan.checklist_30d.map((step, idx) => (
                              <li key={idx}>{step}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}
                </section>
              )}

              {active.summary && (
                <section>
                  <div className="drawer-section-title">Summary</div>
                  <p className="muted" style={{ fontSize: "0.88rem", lineHeight: 1.6 }}>
                    {active.summary}
                  </p>
                </section>
              )}

              <section>
                <div className="drawer-section-title">
                  Full Description {loading ? "(loading…)" : ""}
                </div>
                <div style={{ color: "var(--text-secondary)", fontSize: "0.86rem", lineHeight: 1.65 }}>
                  {paragraphs.map((p, idx) => (
                    <p key={idx} style={{ marginBottom: 12 }}>
                      {p}
                    </p>
                  ))}
                </div>
              </section>
            </div>

            <div className="drawer-footer">
              <span className="subtle mono" style={{ fontSize: "0.75rem" }}>
                Posted {formatDate(active.created_at)}
              </span>
              <div className="job-footer-actions">
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => onSave(active.id)}
                >
                  <Bookmark size={14} /> Save
                </button>
                {applyHref && (
                  <motion.a
                    className="btn btn-platinum btn-sm"
                    href={applyHref}
                    target="_blank"
                    rel="noopener noreferrer"
                    whileTap={{ scale: 0.98 }}
                    onClick={() => onApply(active.id)}
                  >
                    Apply <ArrowUpRight size={14} />
                  </motion.a>
                )}
              </div>
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}
