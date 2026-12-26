import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { OtpInput } from "../components/OtpInput";
import { ResumeAuditCard } from "../components/ResumeAuditCard";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../lib/api";
import type { ResumeUploadResponse, User } from "../lib/types";

interface PasswordAuthResponse {
  access_token: string;
  user: User;
}

interface OtpSendResponse {
  message: string;
  email: string;
  expires_in: number;
  cooldown_seconds: number;
  delivery: "console" | "smtp";
}

interface OtpVerifyResponse {
  access_token: string;
  refresh_token: string;
  is_new_user: boolean;
  has_resume: boolean;
  user: User;
}

function OtpAuthFlow({ mode }: { mode: "login" | "register" }) {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [step, setStep] = useState<"email" | "otp">("email");
  const [usePassword, setUsePassword] = useState(false);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [delivery, setDelivery] = useState<"console" | "smtp" | null>(null);
  const [cooldown, setCooldown] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = window.setInterval(() => {
      setCooldown((prev) => (prev <= 1 ? 0 : prev - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [cooldown]);

  const handleSendOtp = async (e?: FormEvent) => {
    if (e) e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiRequest<OtpSendResponse>("/auth/otp/send", {
        method: "POST",
        body: JSON.stringify({
          email: email.trim().toLowerCase(),
          purpose: mode,
        }),
      });
      setDelivery(res.delivery);
      setCooldown(res.cooldown_seconds || 60);
      setOtp("");
      setStep("otp");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send verification code.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerifyOtp = async (e: FormEvent) => {
    e.preventDefault();
    if (otp.length !== 6) {
      setError("Enter all 6 digits of your verification code.");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiRequest<OtpVerifyResponse>("/auth/otp/verify", {
        method: "POST",
        body: JSON.stringify({
          email: email.trim().toLowerCase(),
          otp,
          full_name: fullName.trim() || undefined,
        }),
      });
      login(res.access_token, res.user, res.refresh_token);
      if (res.is_new_user || !res.has_resume) {
        navigate("/onboarding");
      } else {
        navigate("/");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handlePasswordLogin = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiRequest<PasswordAuthResponse>("/users/login", {
        method: "POST",
        body: JSON.stringify({ email: email.trim().toLowerCase(), password }),
      });
      login(res.access_token, res.user);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  if (usePassword) {
    return (
      <main className="auth-wrap">
        <div className="auth-card">
          <h1>Admin / Password Sign In</h1>
          <p className="muted">Use your email and password if you prefer legacy sign-in.</p>
          {error && <div className="form-error" role="alert">{error}</div>}
          <form onSubmit={handlePasswordLogin}>
            <div className="field">
              <label className="label" htmlFor="pw-email">Email</label>
              <input
                id="pw-email"
                className="input"
                type="email"
                autoComplete="email"
                required
                placeholder="admin@jobai.local"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div className="field">
              <label className="label" htmlFor="pw-password">Password</label>
              <input
                id="pw-password"
                className="input"
                type="password"
                autoComplete="current-password"
                required
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-platinum" style={{ width: "100%" }} disabled={submitting}>
              {submitting ? "Signing in…" : "Sign in with password"}
            </button>
          </form>
          <p className="subtle" style={{ marginTop: 18, fontSize: 13, textAlign: "center" }}>
            <button
              type="button"
              className="auth-link-btn"
              onClick={() => {
                setError(null);
                setUsePassword(false);
              }}
            >
              Back to Email OTP sign-in
            </button>
          </p>
        </div>
      </main>
    );
  }

  return (
    <main className="auth-wrap">
      <div className="auth-card">
        <h1>{mode === "register" ? "Create your account" : "Welcome back"}</h1>
        <p className="muted">
          {step === "email"
            ? "We'll send a single-use 6-digit verification code to your email — no password required."
            : `Enter the 6-digit code sent to ${email.trim().toLowerCase()}.`}
        </p>

        {error && <div className="form-error" role="alert">{error}</div>}

        {step === "otp" && delivery === "console" && (
          <div className="otp-dev-banner">
            Local dev mode: check your backend terminal for the 6-digit code.
          </div>
        )}

        {step === "email" ? (
          <form onSubmit={handleSendOtp}>
            {mode === "register" && (
              <div className="field">
                <label className="label" htmlFor="otp-name">Full Name (optional)</label>
                <input
                  id="otp-name"
                  className="input"
                  type="text"
                  autoComplete="name"
                  placeholder="Alex Morgan"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                />
              </div>
            )}
            <div className="field">
              <label className="label" htmlFor="otp-email">Email</label>
              <input
                id="otp-email"
                className="input"
                type="email"
                autoComplete="email"
                required
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-platinum" style={{ width: "100%" }} disabled={submitting}>
              {submitting ? "Sending code…" : "Send Verification Code"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleVerifyOtp}>
            <div className="field">
              <label className="label">6-Digit Code</label>
              <OtpInput value={otp} onChange={setOtp} disabled={submitting} />
            </div>
            <button
              type="submit"
              className="btn btn-platinum"
              style={{ width: "100%" }}
              disabled={submitting || otp.length !== 6}
            >
              {submitting ? "Verifying…" : "Verify & Continue"}
            </button>
            <div className="otp-meta-row">
              <button
                type="button"
                className="auth-link-btn"
                onClick={() => {
                  setStep("email");
                  setOtp("");
                  setError(null);
                }}
              >
                Change email
              </button>
              <button
                type="button"
                className="auth-link-btn"
                disabled={cooldown > 0 || submitting}
                onClick={() => void handleSendOtp()}
              >
                {cooldown > 0 ? `Resend in ${cooldown}s` : "Resend code"}
              </button>
            </div>
          </form>
        )}

        <div className="auth-footer-links">
          {mode === "login" ? (
            <>
              <span>
                New here? <Link to="/signup">Create an account</Link>
              </span>
              <button
                type="button"
                className="auth-link-btn"
                onClick={() => {
                  setError(null);
                  setUsePassword(true);
                }}
              >
                Use password (Admin)
              </button>
            </>
          ) : (
            <span>
              Already have an account? <Link to="/login">Sign in</Link>
            </span>
          )}
        </div>
      </div>
    </main>
  );
}

export function LoginPage() {
  return <OtpAuthFlow mode="login" />;
}

export function SignupPage() {
  return <OtpAuthFlow mode="register" />;
}

export function OnboardingPage() {
  const { user, loading, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [auditResult, setAuditResult] = useState<ResumeUploadResponse | null>(null);

  useEffect(() => {
    if (!loading && !user) {
      navigate("/login");
    }
  }, [loading, user, navigate]);

  return (
    <main className="auth-wrap">
      <div className="auth-card auth-card-wide">
        <h1>Upload your resume</h1>
        <p className="muted">
          Get an instant ATS score, red-flag check, and automatically synced skills before browsing roles.
        </p>
        <ResumeAuditCard
          profile={auditResult?.profile ?? null}
          audit={auditResult?.audit ?? null}
          compact
          title="Resume Onboarding Check"
          subtitle="Supports PDF or DOCX up to 5 MB. You can always update this later in your profile."
          onUploaded={async (res) => {
            setAuditResult(res);
            await refreshUser();
          }}
        />
        <div style={{ display: "flex", gap: 10, justifyContent: "flex-end", marginTop: 20 }}>
          <button type="button" className="btn" onClick={() => navigate("/")}>
            {auditResult ? "Browse matched jobs" : "Skip for now"}
          </button>
          {auditResult && (
            <button type="button" className="btn btn-platinum" onClick={() => navigate("/")}>
              Continue to Jobs
            </button>
          )}
        </div>
      </div>
    </main>
  );
}
