import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowUpRight, Bookmark, Check, X } from "lucide-react";
import { apiRequest, formatDate, safeHttpUrl } from "../lib/api";
import type { Job } from "../lib/types";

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
  const [fullJob, setFullJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!job) {
      setFullJob(null);
      return;
    }
    setFullJob(job);
    setLoading(true);
    apiRequest<Job>(`/jobs/${job.id}`)
      .then(setFullJob)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [job]);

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
                    {Math.max(0, Math.min(100, active.score ?? 0))}% Match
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
