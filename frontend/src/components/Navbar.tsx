import { useEffect, useRef, useState } from "react";
import { NavLink, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown, LogOut, Shield, SlidersHorizontal, User as UserIcon } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

type NavView = "discover" | "saved" | "roadmap";

export function Navbar() {
  const { user, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  const currentView: NavView | null =
    location.pathname === "/"
      ? ((params.get("view") as NavView) || "discover")
      : null;

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const handleLogout = () => {
    setMenuOpen(false);
    logout();
    showToast("Signed out.", "info");
    navigate("/");
  };

  const segments: Array<{ key: NavView; label: string; to: string }> = [
    { key: "discover", label: "Discover Jobs", to: "/" },
    { key: "saved", label: "Saved", to: "/?view=saved" },
    { key: "roadmap", label: "Skill Roadmap", to: "/?view=roadmap" },
  ];

  const initial = (user?.name || "U").trim().charAt(0).toUpperCase();

  return (
    <div className="nav-outer">
      <header className="nav-pill">
        <NavLink to="/" className="brand">
          <span className="brand-mark" aria-hidden="true">J</span>
          <span>JobAI</span>
        </NavLink>

        <nav className="nav-segments" aria-label="Workspace views">
          {segments.map((seg) => {
            const active = currentView === seg.key;
            return (
              <NavLink
                key={seg.key}
                to={seg.to}
                className={`nav-seg-btn ${active ? "active" : ""}`}
              >
                {active && (
                  <motion.span
                    layoutId="nav-active-pill"
                    className="nav-seg-bg"
                    transition={{ type: "spring", stiffness: 420, damping: 34 }}
                  />
                )}
                {seg.label}
              </NavLink>
            );
          })}
        </nav>

        <div className="nav-right" ref={menuRef}>
          {user ? (
            <>
              <button
                type="button"
                className="profile-pill-btn"
                onClick={() => setMenuOpen((prev) => !prev)}
                aria-expanded={menuOpen}
                aria-haspopup="menu"
              >
                <span className="profile-avatar" aria-hidden="true">{initial}</span>
                <span>{user.name}</span>
                <ChevronDown size={13} className="muted" />
              </button>

              <AnimatePresence>
                {menuOpen && (
                  <motion.div
                    className="profile-dropdown"
                    role="menu"
                    initial={{ opacity: 0, y: 6, scale: 0.98 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 4, scale: 0.98 }}
                    transition={{ duration: 0.14 }}
                  >
                    <div className="dropdown-meta">
                      <div style={{ fontWeight: 600, fontSize: "0.82rem" }}>{user.name}</div>
                      <div className="subtle" style={{ fontSize: "0.74rem" }}>{user.email}</div>
                    </div>
                    <NavLink
                      to="/profile"
                      className="dropdown-item"
                      role="menuitem"
                      onClick={() => setMenuOpen(false)}
                    >
                      <UserIcon size={14} /> Profile &amp; Skills
                    </NavLink>
                    <NavLink
                      to="/?view=roadmap"
                      className="dropdown-item"
                      role="menuitem"
                      onClick={() => setMenuOpen(false)}
                    >
                      <SlidersHorizontal size={14} /> Skill Roadmap
                    </NavLink>
                    {user.role === "admin" && (
                      <NavLink
                        to="/admin"
                        className="dropdown-item"
                        role="menuitem"
                        onClick={() => setMenuOpen(false)}
                      >
                        <Shield size={14} /> Admin Console
                      </NavLink>
                    )}
                    <button
                      type="button"
                      className="dropdown-item danger"
                      role="menuitem"
                      onClick={handleLogout}
                    >
                      <LogOut size={14} /> Sign out
                    </button>
                  </motion.div>
                )}
              </AnimatePresence>
            </>
          ) : (
            <>
              <NavLink to="/login" className="btn btn-sm">Sign in</NavLink>
              <NavLink to="/signup" className="btn btn-platinum btn-sm">Sign up</NavLink>
            </>
          )}
        </div>
      </header>
    </div>
  );
}
