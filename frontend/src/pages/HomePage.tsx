import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowUpRight, MapPin, RefreshCw, Search, SlidersHorizontal, X } from "lucide-react";
import { FilterDropdown, type DropdownOption } from "../components/FilterDropdown";
import { GuiderPanel } from "../components/GuiderPanel";
import { JobCard } from "../components/JobCard";
import { JobDetailDrawer } from "../components/JobDetailDrawer";
import { EmptyState, ErrorState, JobListSkeleton } from "../components/StateBox";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest } from "../lib/api";
import type { Job, JobGuiderResponse, JobSearchResponse } from "../lib/types";

type Mode = "search" | "recommend" | "saved";
const PAGE_SIZE = 10;

const CATEGORY_OPTIONS: DropdownOption[] = [
  { value: "", label: "All Categories" },
  { value: "Data Science & AI", label: "Data Science & AI" },
  { value: "Software Engineering", label: "Software Engineering" },
  { value: "Frontend", label: "Frontend" },
  { value: "Cloud & DevOps", label: "Cloud & DevOps" },
  { value: "Mobile Development", label: "Mobile Development" },
  { value: "Design & UX", label: "Design & UX" },
  { value: "General IT", label: "General IT" },
];

const JOB_TYPE_OPTIONS: DropdownOption[] = [
  { value: "", label: "All Types" },
  { value: "Full-time", label: "Full-time" },
  { value: "Internship", label: "Internship" },
  { value: "Contract", label: "Contract" },
  { value: "Part-time", label: "Part-time" },
];

const SORT_OPTIONS: DropdownOption[] = [
  { value: "score", label: "Highest Match" },
  { value: "latest", label: "Latest First" },
  { value: "title", label: "Title A–Z" },
];

export function HomePage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const navView = searchParams.get("view") || "discover";

  const [mode, setMode] = useState<Mode>("search");
  const [q, setQ] = useState("");
  const [skills, setSkills] = useState("");
  const [category, setCategory] = useState("");
  const [jobType, setJobType] = useState("");
  const [location, setLocation] = useState("");
  const [remote, setRemote] = useState(false);
  const [sortBy, setSortBy] = useState("score");
  const [bestMatchOnly, setBestMatchOnly] = useState(false);
  const [maxTwoMissing, setMaxTwoMissing] = useState(false);
  const [expMatchOnly, setExpMatchOnly] = useState(false);

  const [jobs, setJobs] = useState<Job[]>([]);
  const [statusText, setStatusText] = useState("");
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [guider, setGuider] = useState<JobGuiderResponse | null>(null);
  const [guiderError, setGuiderError] = useState<string | null>(null);
  const [selectedJob, setSelectedJob] = useState<Job | null>(null);
  const [syncing, setSyncing] = useState(false);

  // Sync top floating navbar view switcher -> active tab mode
  useEffect(() => {
    if (navView === "saved") {
      setMode("saved");
    } else if (navView === "discover" && mode === "saved") {
      setMode("search");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [navView]);

  const userSkills = useMemo(() => {
    const raw = user?.skills || "";
    return new Set(
      raw
        .split(",")
        .map((s) => s.trim().toLowerCase())
        .filter(Boolean)
    );
  }, [user?.skills]);

  const fetchJobs = useCallback(
    async (targetMode: Mode, nextOffset: number, append: boolean, skillOverride?: string) => {
      if ((targetMode === "recommend" || targetMode === "saved") && !user) {
        showToast("Please sign in to view personalized results.", "info");
        navigate("/login");
        return;
      }

      if (!append) setLoading(true);
      setError(null);
      const effectiveSkills = skillOverride !== undefined ? skillOverride : skills;

      try {
        if (targetMode === "search") {
          const params = new URLSearchParams();
          if (q.trim()) params.set("q", q.trim());
          if (effectiveSkills.trim()) params.set("skills", effectiveSkills.trim());
          if (category) params.set("category", category);
          if (jobType) params.set("job_type", jobType);
          if (location.trim()) params.set("location", location.trim());
          if (remote) params.set("remote", "true");
          params.set("sort_by", sortBy);
          params.set("limit", String(PAGE_SIZE));
          params.set("offset", String(nextOffset));

          const data = await apiRequest<JobSearchResponse>(`/jobs/search?${params.toString()}`);
          setJobs((prev) => (append ? [...prev, ...data.items] : data.items));
          setOffset(nextOffset + data.items.length);
          setHasMore(nextOffset + data.items.length < data.total);
          setStatusText(`${data.total} role${data.total === 1 ? "" : "s"}`);
        } else if (targetMode === "recommend") {
          const recParams = new URLSearchParams({ limit: "25" });
          if (bestMatchOnly) recParams.set("min_match", "80");
          if (maxTwoMissing) recParams.set("max_missing", "2");
          if (expMatchOnly) recParams.set("experience_match", "true");
          const data = await apiRequest<Job[]>(`/users/recommend?${recParams.toString()}`);
          setJobs(data);
          setOffset(data.length);
          setHasMore(false);
          setStatusText(`${data.length} ranked match${data.length === 1 ? "" : "es"}`);
        } else {
          const data = await apiRequest<Job[]>(`/users/me/saved?limit=${PAGE_SIZE}&offset=${nextOffset}`);
          setJobs((prev) => (append ? [...prev, ...data] : data));
          setOffset(nextOffset + data.length);
          setHasMore(data.length === PAGE_SIZE);
          setStatusText(`${append ? offset + data.length : data.length} saved`);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load jobs.");
        setHasMore(false);
      } finally {
        setLoading(false);
      }
    },
    [user, q, skills, category, jobType, location, remote, sortBy, bestMatchOnly, maxTwoMissing, expMatchOnly, navigate, showToast, offset]
  );

  useEffect(() => {
    if (navView !== "roadmap") {
      void fetchJobs(mode, 0, false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, category, jobType, remote, sortBy, bestMatchOnly, maxTwoMissing, expMatchOnly, navView]);

  useEffect(() => {
    if (!user) {
      setGuider(null);
      setGuiderError(null);
      return;
    }
    apiRequest<JobGuiderResponse>("/users/job-guider")
      .then((res) => {
        setGuider(res);
        setGuiderError(null);
      })
      .catch((err) => setGuiderError(err instanceof Error ? err.message : "Unavailable"));
  }, [user]);

  const handleSearch = (e: FormEvent) => {
    e.preventDefault();
    setMode("search");
    if (navView !== "discover") setSearchParams({});
    void fetchJobs("search", 0, false);
  };

  const handleSelectGapSkill = (skill: string) => {
    setSkills(skill);
    setMode("search");
    if (navView !== "discover") setSearchParams({});
    void fetchJobs("search", 0, false, skill);
  };

  const handleOpenDetail = (job: Job) => {
    setSelectedJob(job);
    if (user) {
      apiRequest(`/jobs/${job.id}/click`, { method: "POST" }).catch(() => {});
    }
  };

  const handleApply = (jobId: number) => {
    if (user) {
      apiRequest(`/jobs/${jobId}/apply`, { method: "POST" }).catch(() => {});
    }
  };

  const handleToggleSave = async (jobId: number) => {
    if (!user) {
      showToast("Sign in to bookmark jobs.", "info");
      navigate("/login");
      return;
    }
    try {
      if (mode === "saved") {
        await apiRequest(`/jobs/${jobId}/save`, { method: "DELETE" });
        showToast("Removed from saved.", "info");
        void fetchJobs("saved", 0, false);
      } else {
        const res = await apiRequest<{ message: string }>(`/jobs/${jobId}/save`, { method: "POST" });
        showToast(res.message || "Job saved.", "success");
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Action failed.", "error");
    }
  };

  const handleSyncLiveJobs = async () => {
    setSyncing(true);
    try {
      const res = await apiRequest<{
        status: string;
        inserted: number;
        skipped: number;
      }>("/jobs/sync", { method: "POST" });

      if (res.status === "cooldown") {
        showToast("Already synced moments ago. Try again shortly.", "info");
      } else if (res.status === "in_progress") {
        showToast("Live job sync is already running.", "info");
      } else {
        showToast(
          res.inserted > 0
            ? `Added ${res.inserted} new live job${res.inserted === 1 ? "" : "s"} (${res.skipped} already indexed).`
            : `All live jobs are up to date (${res.skipped} checked).`,
          "success"
        );
        void fetchJobs(mode, 0, false);
        if (user) {
          apiRequest<JobGuiderResponse>("/users/job-guider")
            .then(setGuider)
            .catch(() => {});
        }
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Live sync failed.", "error");
    } finally {
      setSyncing(false);
    }
  };

  const hasActiveFilters = Boolean(q || skills || category || jobType || location || remote);

  const resetFilters = () => {
    setQ("");
    setSkills("");
    setCategory("");
    setJobType("");
    setLocation("");
    setRemote(false);
    setSortBy("score");
    setMode("search");
    void fetchJobs("search", 0, false, "");
  };

  /* ── Skill Roadmap View ── */
  if (navView === "roadmap") {
    return (
      <main className="container">
        <section className="page-header">
          <h1>Skill Roadmap</h1>
          <p>
            Prioritized technical gaps inferred from your matched roles. Click any skill to filter
            live openings requiring it.
          </p>
        </section>

        <GuiderPanel
          isAuthenticated={Boolean(user)}
          data={guider}
          error={guiderError}
          activeSkillFilter={skills}
          onSelectGapSkill={handleSelectGapSkill}
        />

        {user && guider && guider.missing_skills.length > 0 && (
          <section className="roadmap-grid" style={{ marginTop: 20 }}>
            {guider.missing_skills.map((skill, idx) => (
              <motion.div
                key={skill}
                className="panel"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.05 }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                  <span className="pill">
                    <span className="gap-dot" aria-hidden="true" />
                    Priority {idx + 1}
                  </span>
                  <span className="subtle mono" style={{ fontSize: "0.72rem" }}>
                    {guider.domain.name}
                  </span>
                </div>
                <h2 style={{ fontSize: "1.15rem", marginBottom: 8 }}>{skill}</h2>
                <p className="muted" style={{ fontSize: "0.82rem", marginBottom: 14 }}>
                  Frequently requested across your matched openings. Strengthening {skill} expands
                  your tier-1 match pool.
                </p>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => handleSelectGapSkill(skill)}
                >
                  Filter jobs using {skill} <ArrowUpRight size={13} />
                </button>
              </motion.div>
            ))}
          </section>
        )}
      </main>
    );
  }

  return (
    <main className="container">
      <section className="page-header">
        <h1>Career intelligence for engineers</h1>
        <p>
          High-signal discovery across LinkedIn, Indeed, and Naukri — ranked against your actual
          stack with zero noise.
        </p>
      </section>

      {/* Spacious 2-Row Raycast-Style Command Search Dock */}
      <form className="command-dock" onSubmit={handleSearch} aria-label="Job command search">
        <div className="command-primary-row">
          <div className="cmd-field cmd-main">
            <Search size={15} className="subtle" aria-hidden="true" />
            <input
              className="cmd-input"
              type="search"
              placeholder="Search job title, company, or summary…"
              aria-label="Keyword search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>

          <span className="cmd-divider" aria-hidden="true" />

          <div className="cmd-field cmd-skills">
            <SlidersHorizontal size={14} className="subtle" aria-hidden="true" />
            <input
              className="cmd-input"
              type="text"
              placeholder="Filter by skills (e.g. python, docker, aws)"
              aria-label="Skills filter"
              value={skills}
              onChange={(e) => setSkills(e.target.value)}
            />
            {skills && (
              <button
                type="button"
                className="cmd-clear-inline"
                aria-label="Clear skills filter"
                onClick={() => handleSelectGapSkill("")}
              >
                <X size={13} />
              </button>
            )}
          </div>

          <motion.button
            type="submit"
            className="btn btn-platinum cmd-search-btn"
            whileTap={{ scale: 0.98 }}
          >
            Search
          </motion.button>
        </div>

        <div className="command-facet-row">
          <div className="facet-group">
            <FilterDropdown
              label="Category"
              value={category}
              options={CATEGORY_OPTIONS}
              onChange={setCategory}
              placeholder="All Categories"
            />
            <FilterDropdown
              label="Job type"
              value={jobType}
              options={JOB_TYPE_OPTIONS}
              onChange={setJobType}
              placeholder="All Types"
            />
            <div className="facet-location-wrap">
              <MapPin size={13} className="subtle" aria-hidden="true" />
              <input
                className="facet-location-input"
                type="text"
                placeholder="Location"
                aria-label="Location filter"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
              />
            </div>
            <button
              type="button"
              className={`cmd-remote-toggle ${remote ? "active" : ""}`}
              aria-pressed={remote}
              onClick={() => setRemote((prev) => !prev)}
            >
              Remote only
            </button>
          </div>

          {hasActiveFilters && (
            <button type="button" className="facet-reset-link" onClick={resetFilters}>
              <X size={12} /> Clear all
            </button>
          )}
        </div>
      </form>

      {/* AI Career Guider Intelligence Panel */}
      <GuiderPanel
        isAuthenticated={Boolean(user)}
        data={guider}
        error={guiderError}
        activeSkillFilter={skills}
        onSelectGapSkill={handleSelectGapSkill}
        onViewRecommended={() => setMode("recommend")}
      />

      {/* Compact Results & Mode Bar */}
      <div className="results-bar">
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          <div className="nav-segments" role="tablist" aria-label="Job ranking mode">
            {(
              [
                ["search", "All Jobs"],
                ["recommend", "Recommended"],
                ["saved", "Saved"],
              ] as Array<[Mode, string]>
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={mode === key}
                className={`nav-seg-btn ${mode === key ? "active" : ""}`}
                onClick={() => setMode(key)}
              >
                {mode === key && (
                  <motion.span
                    layoutId="mode-active-pill"
                    className="nav-seg-bg"
                    transition={{ type: "spring", stiffness: 420, damping: 34 }}
                  />
                )}
                {label}
              </button>
            ))}
          </div>

          {user && (
            <div className="smart-filter-pills" role="group" aria-label="Resume-aware smart filters">
              <button
                type="button"
                className={`cmd-remote-toggle ${mode === "recommend" && bestMatchOnly ? "active" : ""}`}
                aria-pressed={bestMatchOnly}
                onClick={() => {
                  const next = !bestMatchOnly;
                  setBestMatchOnly(next);
                  if (next) setMode("recommend");
                }}
              >
                Best Matches ≥80%
              </button>
              <button
                type="button"
                className={`cmd-remote-toggle ${mode === "recommend" && maxTwoMissing ? "active" : ""}`}
                aria-pressed={maxTwoMissing}
                onClick={() => {
                  const next = !maxTwoMissing;
                  setMaxTwoMissing(next);
                  if (next) setMode("recommend");
                }}
              >
                Missing ≤ 2 Skills
              </button>
              <button
                type="button"
                className={`cmd-remote-toggle ${mode === "recommend" && expMatchOnly ? "active" : ""}`}
                aria-pressed={expMatchOnly}
                onClick={() => {
                  const next = !expMatchOnly;
                  setExpMatchOnly(next);
                  if (next) setMode("recommend");
                }}
              >
                Experience Match
              </button>
            </div>
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-sm"
            disabled={syncing}
            onClick={() => void handleSyncLiveJobs()}
            title="Fetch latest jobs from Remotive and Arbeitnow"
          >
            <RefreshCw size={13} className={syncing ? "spin-icon" : ""} aria-hidden="true" />
            {syncing ? "Syncing…" : "Sync live jobs"}
          </button>
          <span className="subtle mono" style={{ fontSize: "0.78rem" }}>
            {statusText}
          </span>
          <FilterDropdown
            label="Sort roles"
            value={sortBy}
            options={SORT_OPTIONS}
            onChange={setSortBy}
          />
        </div>
      </div>

      {/* Job Feed */}
      {loading ? (
        <JobListSkeleton count={4} />
      ) : error ? (
        <ErrorState message={error} />
      ) : jobs.length === 0 ? (
        <EmptyState
          title="No matching roles"
          message="Try broadening your filters or clearing the active skill chip."
          action={
            hasActiveFilters ? (
              <button type="button" className="btn btn-sm" onClick={resetFilters}>
                Reset filters
              </button>
            ) : undefined
          }
        />
      ) : (
        <motion.section
          key={mode}
          className="jobs-grid"
          aria-live="polite"
          initial="hidden"
          animate="show"
          variants={{
            hidden: {},
            show: { transition: { staggerChildren: 0.05 } },
          }}
        >
          {jobs.map((job) => (
            <JobCard
              key={job.id}
              job={job}
              userSkills={userSkills}
              isSavedMode={mode === "saved"}
              onOpenDetail={handleOpenDetail}
              onApply={handleApply}
              onToggleSave={handleToggleSave}
            />
          ))}
        </motion.section>
      )}

      {hasMore && !loading && (
        <div style={{ textAlign: "center", marginTop: 24 }}>
          <button
            type="button"
            className="btn"
            onClick={() => void fetchJobs(mode, offset, true)}
          >
            Load more roles
          </button>
        </div>
      )}

      {/* Slide-Over Job Detail Drawer */}
      <JobDetailDrawer
        job={selectedJob}
        userSkills={userSkills}
        onClose={() => setSelectedJob(null)}
        onSave={handleToggleSave}
        onApply={handleApply}
      />
    </main>
  );
}
