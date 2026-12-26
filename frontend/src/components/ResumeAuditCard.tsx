import { useRef, useState, type ChangeEvent, type DragEvent } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Sparkles,
  Upload,
  Wrench,
} from "lucide-react";
import { apiRequest, formatDate } from "../lib/api";
import type { CandidateProfile, ResumeAudit, ResumeUploadResponse } from "../lib/types";

const MAX_BYTES = 5 * 1024 * 1024;
const ALLOWED_EXT = [".pdf", ".docx"];

interface ResumeAuditCardProps {
  profile: CandidateProfile | null;
  audit: ResumeAudit | null;
  onUploaded?: (result: ResumeUploadResponse) => void;
  title?: string;
  subtitle?: string;
  compact?: boolean;
}

export function ResumeAuditCard({
  profile,
  audit,
  onUploaded,
  title = "Resume Audit",
  subtitle = "Upload a PDF or DOCX resume (max 5 MB) to extract skills and get an instant ATS audit.",
  compact = false,
}: ResumeAuditCardProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const validateAndUpload = async (file: File) => {
    setError(null);
    const lower = file.name.toLowerCase();
    if (!ALLOWED_EXT.some((ext) => lower.endsWith(ext))) {
      setError("Only PDF (.pdf) and Word (.docx) resumes are supported.");
      return;
    }
    if (file.size === 0) {
      setError("The selected file is empty.");
      return;
    }
    if (file.size > MAX_BYTES) {
      setError("File exceeds the 5 MB limit. Please upload a smaller PDF or DOCX.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setUploading(true);
    try {
      const res = await apiRequest<ResumeUploadResponse>("/users/me/resume", {
        method: "POST",
        body: formData,
      });
      onUploaded?.(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not analyze resume.");
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) void validateAndUpload(file);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) void validateAndUpload(file);
  };

  const activeAudit = audit ?? profile?.latest_audit ?? null;

  return (
    <section className={compact ? "resume-audit-wrap compact" : "panel resume-audit-wrap"}>
      <div className="resume-audit-header">
        <div>
          <h2 style={{ fontSize: 16, marginBottom: 4 }}>{title}</h2>
          <p className="muted" style={{ fontSize: 13 }}>{subtitle}</p>
        </div>
        {activeAudit && (
          <div className="score-pill" aria-label={`Resume score ${activeAudit.overall_score} out of 100`}>
            <span className="score-num">{activeAudit.overall_score}</span>
            <span>/ 100</span>
          </div>
        )}
      </div>

      <div
        className={`resume-dropzone${dragging ? " dragging" : ""}${uploading ? " uploading" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => !uploading && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if ((e.key === "Enter" || e.key === " ") && !uploading) {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        aria-label="Upload PDF or DOCX resume"
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          onChange={handleFileChange}
          hidden
        />
        {uploading ? (
          <div className="resume-drop-inner">
            <div className="spinner" style={{ margin: 0, width: 18, height: 18 }} />
            <span>Parsing &amp; auditing resume…</span>
          </div>
        ) : (
          <div className="resume-drop-inner">
            <Upload size={16} aria-hidden="true" />
            <span>
              {profile?.filename
                ? `Replace "${profile.filename}" — drop PDF/DOCX or click to browse`
                : "Drop your PDF or DOCX resume here, or click to browse"}
            </span>
          </div>
        )}
      </div>

      {error && (
        <div className="form-error" role="alert" style={{ marginTop: 12, marginBottom: 0 }}>
          {error}
        </div>
      )}

      {activeAudit && (
        <div className="resume-audit-body">
          {profile && (
            <div className="resume-meta-strip">
              <span className="resume-meta-chip">
                <FileText size={13} aria-hidden="true" />
                {profile.headline || "Candidate Profile"}
              </span>
              {profile.experience_level && profile.experience_level !== "unknown" && (
                <span className="resume-meta-chip mono">
                  {profile.experience_level}
                  {profile.years_experience != null ? ` · ${profile.years_experience}y` : ""}
                </span>
              )}
              <span className="resume-meta-chip mono">
                {activeAudit.provider}
                {activeAudit.used_fallback ? " (fallback)" : ""}
              </span>
              {activeAudit.created_at && (
                <span className="subtle" style={{ fontSize: 12, marginLeft: "auto" }}>
                  Audited {formatDate(activeAudit.created_at)}
                </span>
              )}
            </div>
          )}

          <div className="resume-audit-grid">
            <div className="resume-audit-col">
              <div className="resume-col-title emerald">
                <CheckCircle2 size={14} aria-hidden="true" />
                What is Good
              </div>
              <ul className="resume-list">
                {activeAudit.strengths.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>

            <div className="resume-audit-col">
              <div className="resume-col-title amber">
                <AlertTriangle size={14} aria-hidden="true" />
                Red Flags
              </div>
              <ul className="resume-list">
                {activeAudit.red_flags.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
            </div>
          </div>

          {activeAudit.missing_skills.length > 0 && (
            <div className="resume-section-block">
              <div className="resume-col-title">
                <Sparkles size={14} aria-hidden="true" />
                What is Missing
              </div>
              <div className="pill-row">
                {activeAudit.missing_skills.map((skill) => (
                  <span key={skill} className="pill">
                    <span className="gap-dot" aria-hidden="true" />
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          )}

          {activeAudit.quick_fixes.length > 0 && (
            <div className="resume-section-block">
              <div className="resume-col-title">
                <Wrench size={14} aria-hidden="true" />
                Quick Fixes
              </div>
              <ul className="resume-list">
                {activeAudit.quick_fixes.map((fix, idx) => (
                  <li key={idx}>{fix}</li>
                ))}
              </ul>
            </div>
          )}

          {profile && profile.skills.length > 0 && (
            <div className="resume-section-block">
              <div className="resume-col-title">Extracted Skills ({profile.skills.length})</div>
              <div className="pill-row">
                {profile.skills.slice(0, 16).map((skill) => (
                  <span key={skill} className="pill matched">
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
