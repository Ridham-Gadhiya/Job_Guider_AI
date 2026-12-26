import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ResumeAuditCard } from "../components/ResumeAuditCard";
import { EmptyState, LoadingState } from "../components/StateBox";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { apiRequest, formatDate } from "../lib/api";
import type { ActivityItem, CandidateProfile } from "../lib/types";

export function ProfilePage() {
  const { user, loading, logout, refreshUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [skills, setSkills] = useState("");
  const [preferences, setPreferences] = useState("");
  const [activity, setActivity] = useState<ActivityItem[]>([]);
  const [candidateProfile, setCandidateProfile] = useState<CandidateProfile | null>(null);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  useEffect(() => {
    if (!loading && !user) {
      navigate("/login");
      return;
    }
    if (user) {
      setName(user.name || "");
      setSkills(user.skills || "");
      setPreferences(user.preferences || "");
      apiRequest<ActivityItem[]>("/users/me/activity")
        .then(setActivity)
        .catch(() => setActivity([]));
      apiRequest<{ profile: CandidateProfile | null }>("/users/me/profile")
        .then((res) => setCandidateProfile(res.profile))
        .catch(() => setCandidateProfile(null));
    }
  }, [user, loading, navigate]);

  if (loading || !user) {
    return (
      <main className="container">
        <LoadingState message="Loading profile…" />
      </main>
    );
  }

  const handleSaveProfile = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/users/me", {
        method: "PUT",
        body: JSON.stringify({
          name: name.trim(),
          skills: skills.trim(),
          preferences: preferences.trim(),
        }),
      });
      await refreshUser();
      showToast("Profile updated.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Update failed.", "error");
    }
  };

  const handlePasswordChange = async (e: FormEvent) => {
    e.preventDefault();
    if (newPassword !== confirmPassword) {
      showToast("New passwords do not match.", "error");
      return;
    }
    try {
      await apiRequest("/users/me/password", {
        method: "PUT",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      showToast("Password updated.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Password update failed.", "error");
    }
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm("Permanently delete your account and all saved activity?")) return;
    try {
      await apiRequest("/users/me", { method: "DELETE" });
      logout();
      navigate("/");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Could not delete account.", "error");
    }
  };

  return (
    <main className="container">
      <div className="two-col">
        <aside className="panel">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
            <h1 style={{ fontSize: 20 }}>{user.name}</h1>
            <span className="pill matched mono">{user.role}</span>
          </div>
          <p className="muted" style={{ fontSize: 13 }}>{user.email}</p>
          <div className="stat-grid">
            <div className="stat-card">
              <div className="stat-label">Applies</div>
              <div className="stat-value">{user.applications ?? 0}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Saved</div>
              <div className="stat-value">{user.saved_count ?? 0}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Views</div>
              <div className="stat-value">{user.clicks ?? 0}</div>
            </div>
          </div>
        </aside>

        <div style={{ display: "grid", gap: 20 }}>
          <ResumeAuditCard
            profile={candidateProfile}
            audit={candidateProfile?.latest_audit ?? null}
            onUploaded={async (res) => {
              setCandidateProfile(res.profile);
              await refreshUser();
              showToast(`Resume audited — score ${res.audit.overall_score}/100.`, "success");
            }}
          />

          <section className="panel">
            <h2 style={{ fontSize: 16, marginBottom: 14 }}>Profile &amp; Skills</h2>
            <form onSubmit={handleSaveProfile}>
              <div className="field">
                <label className="label" htmlFor="prof-name">Full Name</label>
                <input id="prof-name" className="input" value={name} onChange={(e) => setName(e.target.value)} required />
              </div>
              <div className="field">
                <label className="label" htmlFor="prof-skills">Skills (comma-separated)</label>
                <textarea id="prof-skills" className="textarea" rows={3} value={skills} onChange={(e) => setSkills(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="prof-prefs">Preferences</label>
                <input id="prof-prefs" className="input" value={preferences} onChange={(e) => setPreferences(e.target.value)} placeholder="Remote, Backend, AI/ML" />
              </div>
              <button type="submit" className="btn btn-platinum">Save changes</button>
            </form>
          </section>

          <section className="panel">
            <h2 style={{ fontSize: 16, marginBottom: 14 }}>Recent Activity</h2>
            {activity.length === 0 ? (
              <EmptyState title="No activity yet" message="View, save, or apply to jobs to see your history here." />
            ) : (
              activity.map((item) => (
                <div
                  key={item.id}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: "10px 0",
                    borderBottom: "1px solid var(--border-subtle)",
                    gap: 12,
                  }}
                >
                  <div>
                    <span className="pill matched" style={{ marginRight: 8 }}>{item.action}</span>
                    <Link to={`/job?id=${item.job_id}`}>{item.job_title}</Link>
                    <span className="subtle"> · {item.company}</span>
                  </div>
                  <span className="subtle" style={{ fontSize: 12, whiteSpace: "nowrap" }}>
                    {formatDate(item.created_at)}
                  </span>
                </div>
              ))
            )}
          </section>

          <section className="panel">
            <h2 style={{ fontSize: 16, marginBottom: 14 }}>Change Password</h2>
            <form onSubmit={handlePasswordChange}>
              <div className="field">
                <label className="label" htmlFor="cur-pw">Current Password</label>
                <input id="cur-pw" className="input" type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="new-pw">New Password (min 8 chars)</label>
                <input id="new-pw" className="input" type="password" minLength={8} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="conf-pw">Confirm New Password</label>
                <input id="conf-pw" className="input" type="password" minLength={8} required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
              </div>
              <button type="submit" className="btn">Update password</button>
            </form>
          </section>

          <section className="panel" style={{ borderColor: "rgba(239,68,68,0.35)" }}>
            <h2 style={{ fontSize: 16, color: "#fca5a5", marginBottom: 8 }}>Danger Zone</h2>
            <p className="muted" style={{ fontSize: 13, marginBottom: 14 }}>
              Deleting your account permanently removes your profile, saved jobs, and activity history.
            </p>
            <button type="button" className="btn btn-danger" onClick={() => void handleDeleteAccount()}>
              Delete account
            </button>
          </section>
        </div>
      </div>
    </main>
  );
}
