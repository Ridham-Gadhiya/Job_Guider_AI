import { useState } from "react";
import { Link } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Check, ChevronDown, Sparkles } from "lucide-react";
import type { JobGuiderResponse } from "../lib/types";

interface GuiderPanelProps {
  isAuthenticated: boolean;
  data: JobGuiderResponse | null;
  error: string | null;
  activeSkillFilter: string;
  onSelectGapSkill: (skill: string) => void;
  onViewRecommended?: () => void;
}

export function GuiderPanel({
  isAuthenticated,
  data,
  error,
  activeSkillFilter,
  onSelectGapSkill,
  onViewRecommended,
}: GuiderPanelProps) {
  const [showMeta, setShowMeta] = useState(false);

  if (!isAuthenticated) {
    return (
      <section className="guider-strip" aria-label="AI Career Guider">
        <div className="guider-inner">
          <div className="guider-top">
            <div className="guider-identity">
              <span className="guider-pulse" aria-hidden="true" />
              <span className="guider-title-text">AI Career Guider</span>
            </div>
            <Link to="/login" className="btn btn-platinum btn-sm">
              Sign in to unlock <ArrowRight size={13} />
            </Link>
          </div>
          <p className="muted" style={{ fontSize: "0.84rem", maxWidth: "68ch" }}>
            Sign in for automatic domain detection, matched vs. missing skill breakdowns, and
            click-to-filter career intelligence tailored to your profile.
          </p>
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="guider-strip" aria-label="AI Career Guider">
        <div className="guider-inner">
          <div className="guider-identity">
            <Sparkles size={14} className="muted" />
            <span className="muted" style={{ fontSize: "0.84rem" }}>
              AI Career Guider unavailable: {error}
            </span>
          </div>
        </div>
      </section>
    );
  }

  if (!data) {
    return (
      <section className="guider-strip" aria-label="AI Career Guider">
        <div className="guider-inner">
          <div className="guider-identity">
            <span className="guider-pulse" aria-hidden="true" />
            <span className="muted" style={{ fontSize: "0.84rem" }}>
              Analyzing skill alignment across indexed roles…
            </span>
          </div>
        </div>
      </section>
    );
  }

  const strongest = data.summary.strongest_skills || [];

  return (
    <section className="guider-strip" aria-label="AI Career Guider">
      <div className="guider-inner">
        <div className="guider-top">
          <div className="guider-identity">
            <span className="guider-pulse" aria-hidden="true" />
            <span className="guider-title-text">AI Career Guider</span>
            <span className="pill subtle-meta mono" style={{ fontSize: "0.7rem" }}>
              {data.domain.name}
            </span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
            <span className="guider-telemetry">
              {data.recommended_job_count} matched • {data.meta.latency_ms}ms
            </span>
            <button
              type="button"
              className="guider-expand-btn"
              aria-expanded={showMeta}
              onClick={() => setShowMeta((prev) => !prev)}
            >
              Details
              <ChevronDown
                size={13}
                className={`facet-chevron ${showMeta ? "rotated" : ""}`}
                aria-hidden="true"
              />
            </button>
          </div>
        </div>

        {/* 3-Column Structured Intelligence Grid */}
        <div className="guider-grid">
          <div className="guider-col">
            <div className="guider-col-label">Recommendation</div>
            <p className="guider-headline">{data.summary.headline}</p>
            <p className="guider-action">{data.summary.action}</p>
            {onViewRecommended && (
              <button
                type="button"
                className="btn btn-sm"
                style={{ marginTop: 10 }}
                onClick={onViewRecommended}
              >
                View recommended <ArrowRight size={13} />
              </button>
            )}
          </div>

          <div className="guider-col">
            <div className="guider-col-label">Your Strongest Stack</div>
            {strongest.length > 0 ? (
              <div className="pills-row">
                {strongest.map((skill) => (
                  <span key={skill} className="pill matched">
                    <Check size={11} aria-hidden="true" />
                    {skill}
                  </span>
                ))}
              </div>
            ) : (
              <p className="subtle" style={{ fontSize: "0.8rem" }}>
                Add skills in your <Link to="/profile">profile</Link> to unlock fit scoring.
              </p>
            )}
          </div>

          <div className="guider-col">
            <div className="guider-col-label">Skill Gaps (click to filter)</div>
            {data.missing_skills.length > 0 ? (
              <div className="guider-gaps">
                {data.missing_skills.map((skill) => {
                  const isActive = activeSkillFilter.toLowerCase() === skill.toLowerCase();
                  return (
                    <button
                      key={skill}
                      type="button"
                      className={`gap-chip ${isActive ? "active" : ""}`}
                      onClick={() => onSelectGapSkill(isActive ? "" : skill)}
                    >
                      <span className="gap-dot" aria-hidden="true" />
                      {skill}
                    </button>
                  );
                })}
              </div>
            ) : (
              <p className="subtle" style={{ fontSize: "0.8rem" }}>
                No major skill gaps detected across current matches.
              </p>
            )}
          </div>
        </div>

        {/* Collapsible Technical Telemetry */}
        <AnimatePresence initial={false}>
          {showMeta && (
            <motion.div
              className="guider-meta-drawer"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.18 }}
            >
              <div className="guider-meta-row mono">
                <span>Provider: <strong>{data.meta.provider}</strong></span>
                <span>Prompt: <strong>{data.meta.prompt_version}</strong></span>
                <span>Fallback: <strong>{data.meta.used_fallback ? "yes" : "no"}</strong></span>
                <span>Guardrail: <strong>{data.meta.guardrail_triggered ? "triggered" : "clean"}</strong></span>
                {data.meta.cited_job_ids.length > 0 && (
                  <span>Cited IDs: <strong>{data.meta.cited_job_ids.join(", ")}</strong></span>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </section>
  );
}
