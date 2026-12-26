import type { MouseEvent } from "react";
import { motion } from "framer-motion";
import { ArrowUpRight, Bookmark, Trash2 } from "lucide-react";
import { formatDate, safeHttpUrl } from "../lib/api";
import type { Job } from "../lib/types";

interface JobCardProps {
  job: Job;
  userSkills: Set<string>;
  isSavedMode?: boolean;
  onOpenDetail: (job: Job) => void;
  onApply: (jobId: number) => void;
  onToggleSave: (jobId: number) => void;
}

function companyInitials(company: string | null): string {
  const clean = (company || "?").trim();
  const parts = clean.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return clean.slice(0, 2).toUpperCase();
}

export function JobCard({
  job,
  userSkills,
  isSavedMode = false,
  onOpenDetail,
  onApply,
  onToggleSave,
}: JobCardProps) {
  const skills = (job.skills || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean)
    .slice(0, 9);

  const applyHref = safeHttpUrl(job.source_url);
  const displayScore = Math.max(0, Math.min(100, job.match_pct ?? job.score ?? 0));
  const missingSet = new Set((job.missing_skills || []).map((s) => s.toLowerCase()));
  const expLabel =
    job.experience_fit === "match"
      ? "Exp Match"
      : job.experience_fit === "stretch"
        ? "Stretch"
        : null;

  const handleMouseMove = (e: MouseEvent<HTMLElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.setProperty("--mx", `${e.clientX - rect.left}px`);
    e.currentTarget.style.setProperty("--my", `${e.clientY - rect.top}px`);
  };

  return (
    <motion.article
      className="job-card"
      onMouseMove={handleMouseMove}
      variants={{
        hidden: { opacity: 0, y: 12 },
        show: { opacity: 1, y: 0, transition: { duration: 0.28, ease: [0.22, 1, 0.36, 1] } },
      }}
      whileHover={{ y: -2 }}
      transition={{ duration: 0.18 }}
    >
      <div className="job-header">
        <div className="job-header-left">
          <div className="company-monogram" aria-hidden="true">
            {companyInitials(job.company)}
          </div>
          <div style={{ minWidth: 0 }}>
            <h2 className="job-title">{job.title || "Untitled Role"}</h2>
            <div className="job-meta-row">
              <span style={{ color: "var(--text-primary)", fontWeight: 500 }}>
                {job.company || "Unknown Company"}
              </span>
              <span className="subtle">•</span>
              <span>{job.location || "Location unspecified"}</span>
              {job.source && (
                <>
                  <span className="subtle">•</span>
                  <span>{job.source}</span>
                </>
              )}
              {job.salary && (
                <>
                  <span className="subtle">•</span>
                  <span className="job-salary">{job.salary}</span>
                </>
              )}
            </div>
          </div>
        </div>

        <div className="job-header-right">
          <span className="score-pill" title={job.match_pct != null ? "Hybrid Resume Match %" : "Match / Quality score"}>
            <span className="score-dot" aria-hidden="true" />
            {displayScore}% Match
          </span>
          {expLabel && (
            <span className={`pill ${job.experience_fit === "match" ? "matched" : "subtle-meta"}`}>
              {expLabel}
            </span>
          )}
          {job.job_type && <span className="pill subtle-meta">{job.job_type}</span>}
          {job.is_remote && <span className="pill subtle-meta">Remote</span>}
          <motion.button
            type="button"
            className={`btn btn-icon ${isSavedMode ? "saved" : ""}`}
            aria-label={isSavedMode ? "Remove saved job" : "Bookmark job"}
            whileTap={{ scale: 0.94 }}
            onClick={() => onToggleSave(job.id)}
          >
            {isSavedMode ? <Trash2 size={14} /> : <Bookmark size={14} />}
          </motion.button>
        </div>
      </div>

      {job.summary && <p className="job-summary">{job.summary}</p>}

      {skills.length > 0 && (
        <div className="pills-row">
          {skills.map((skill) => {
            const low = skill.toLowerCase();
            const matched = userSkills.has(low);
            const isGap = !matched && (missingSet.has(low) || userSkills.size > 0);
            return (
              <span key={skill} className={`pill ${matched ? "matched" : isGap ? "missing" : ""}`}>
                {isGap && <span className="gap-dot" aria-hidden="true" />}
                {skill}
              </span>
            );
          })}
          {typeof job.missing_count === "number" && job.missing_count > 0 && (
            <span className="subtle mono" style={{ fontSize: "0.72rem", alignSelf: "center", marginLeft: 4 }}>
              {job.missing_count} missing
            </span>
          )}
        </div>
      )}

      <div className="job-footer">
        <span className="subtle mono" style={{ fontSize: "0.75rem" }}>
          {formatDate(job.created_at)}
        </span>
        <div className="job-footer-actions">
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => onOpenDetail(job)}
          >
            View details
          </button>
          {applyHref && (
            <motion.a
              className="btn btn-platinum btn-sm"
              href={applyHref}
              target="_blank"
              rel="noopener noreferrer"
              whileTap={{ scale: 0.98 }}
              onClick={() => onApply(job.id)}
            >
              Apply <ArrowUpRight size={14} />
            </motion.a>
          )}
        </div>
      </div>
    </motion.article>
  );
}
