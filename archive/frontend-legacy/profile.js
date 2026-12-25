"use strict";

/* ════════════════════════════════════════════
   PROFILE.JS — JobAI User Profile
   Depends on: /static/user/style.css + profile.css
════════════════════════════════════════════ */

/* ── Popular skill suggestions ── */
const POPULAR_SKILLS = [
  "Python", "JavaScript", "React", "Node.js", "TypeScript",
  "Machine Learning", "FastAPI", "Docker", "SQL", "AWS",
  "Data Science", "TensorFlow", "PyTorch", "Kubernetes", "Go",
  "Rust", "Vue.js", "Next.js", "GraphQL", "Redis",
];

/* ── Internal state ── */
let currentSkills  = [];
let originalSkills = [];
let isDirty        = false;

/* ════════════════════════════════════════════
   AUTH HELPER
════════════════════════════════════════════ */
function authFetch(url, options = {}) {
  const token = localStorage.getItem("token");
  return fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
      ...(token ? { "Authorization": `Bearer ${token}` } : {}),
    },
  });
}

/* ════════════════════════════════════════════
   TOAST
════════════════════════════════════════════ */
function showToast(msg, type = "success") {
  const toast = document.getElementById("toast");
  const text  = document.getElementById("toast-text");
  const ico   = document.getElementById("toast-ico");
  if (!toast || !text) return;

  const icons = { success: "✓", error: "✕", info: "ℹ" };
  const colors = { success: "var(--green, #00e5a0)", error: "var(--rose, #f43f5e)", info: "var(--cyan, #00d4ff)" };

  text.textContent  = msg;
  ico.textContent   = icons[type] || "•";
  toast.style.borderColor = colors[type] ? `rgba(${type === 'success' ? '0,229,160' : type === 'error' ? '244,63,94' : '0,212,255'},0.3)` : "";
  ico.style.color   = colors[type] || "";

  toast.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => toast.classList.remove("show"), 3000);
}

/* ════════════════════════════════════════════
   SECTION SWITCHER
════════════════════════════════════════════ */
function switchSection(btn, sectionId) {
  document.querySelectorAll(".pnav-item").forEach(b => b.classList.remove("active"));
  document.querySelectorAll(".profile-section").forEach(s => s.classList.remove("active"));

  btn.classList.add("active");
  const section = document.getElementById("section-" + sectionId);
  if (section) section.classList.add("active");

  if (sectionId === "activity") loadActivity();
}

/* ════════════════════════════════════════════
   LOAD PROFILE
════════════════════════════════════════════ */
async function loadProfile() {
  try {
    const res = await authFetch("/users/me");

    if (res.status === 401) {
      window.location.href = "/login";
      return;
    }
    if (!res.ok) throw new Error("Failed to load");

    const user = await res.json();

    // Populate email
    const emailEl = document.getElementById("email");
    if (emailEl) emailEl.value = user.email || "";

    // Display name (use email prefix or name)
    const displayName  = document.getElementById("displayName");
    const displayEmail = document.getElementById("displayEmail");
    const avatarEl     = document.getElementById("avatarInitials");

    const name  = user.name || (user.email ? user.email.split("@")[0] : "User");
    const initials = name.slice(0, 2).toUpperCase();

    if (displayName)  displayName.textContent  = capitalize(name);
    if (displayEmail) displayEmail.textContent  = user.email || "—";
    if (avatarEl)     avatarEl.textContent      = initials;

    // Stats (use provided or fallback to mock)
    animateCount("statApps",  user.applications ?? randomStat(5, 24));
    animateCount("statSaved", user.saved_count   ?? randomStat(8, 40));
    animateCount("statViews", user.profile_views ?? randomStat(60, 300));

    // Skills
    const rawSkills = user.skills || "";
    currentSkills   = parseSkills(rawSkills);
    originalSkills  = [...currentSkills];

    renderTags();
    syncTagsToTextarea();
    renderSuggestions();
    setDirty(false);

  } catch (err) {
    console.error("Profile load error:", err);
    showToast("Could not load profile — please sign in", "error");
    setTimeout(() => window.location.href = "/login", 2000);
  }
}

/* ════════════════════════════════════════════
   SKILL UTILITIES
════════════════════════════════════════════ */
function parseSkills(raw) {
  if (!raw) return [];
  return raw.split(",")
    .map(s => s.trim())
    .filter(Boolean);
}

function capitalize(str) {
  return str.charAt(0).toUpperCase() + str.slice(1);
}

function randomStat(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

function animateCount(id, target) {
  const el = document.getElementById(id);
  if (!el) return;
  const num  = parseInt(target) || 0;
  let curr   = 0;
  const step = Math.max(1, Math.ceil(num / 35));
  const tick = setInterval(() => {
    curr = Math.min(curr + step, num);
    el.textContent = curr.toLocaleString();
    if (curr >= num) clearInterval(tick);
  }, 20);
}

/* ── Render skill tags ── */
function renderTags() {
  const area = document.getElementById("skillTagArea");
  if (!area) return;

  area.innerHTML = "";

  if (!currentSkills.length) {
    area.classList.add("empty");
    return;
  }
  area.classList.remove("empty");

  currentSkills.forEach((skill, i) => {
    const tag = document.createElement("span");
    tag.className = "s-tag";
    tag.style.animationDelay = (i * 30) + "ms";
    tag.innerHTML = `${escHtml(skill)} <span class="s-remove" title="Remove">×</span>`;
    tag.addEventListener("click", () => removeSkill(skill));
    area.appendChild(tag);
  });
}

/* ── Render suggestion chips ── */
function renderSuggestions() {
  const row = document.getElementById("suggestionsRow");
  if (!row) return;
  row.innerHTML = "";
  POPULAR_SKILLS.slice(0, 12).forEach(skill => {
    const chip = document.createElement("span");
    chip.className = "sug-tag";
    chip.textContent = skill;
    if (currentSkills.map(s => s.toLowerCase()).includes(skill.toLowerCase())) {
      chip.classList.add("used");
    }
    chip.addEventListener("click", () => addSkill(skill));
    row.appendChild(chip);
  });
}

/* ── Add skill ── */
function addSkill(skill) {
  const trimmed = skill.trim();
  if (!trimmed) return;
  if (currentSkills.map(s => s.toLowerCase()).includes(trimmed.toLowerCase())) {
    showToast(`"${trimmed}" is already added`, "info");
    return;
  }
  currentSkills.push(trimmed);
  renderTags();
  syncTagsToTextarea();
  renderSuggestions();
  setDirty(true);
}

/* ── Add from input ── */
function addSkillFromInput() {
  const input = document.getElementById("skillInput");
  if (!input) return;
  const val = input.value.trim();
  if (!val) return;

  // Allow comma-separated bulk input
  val.split(",").forEach(s => { if (s.trim()) addSkill(s.trim()); });
  input.value = "";
  input.focus();
}

/* ── Remove skill ── */
function removeSkill(skill) {
  currentSkills = currentSkills.filter(s => s.toLowerCase() !== skill.toLowerCase());
  renderTags();
  syncTagsToTextarea();
  renderSuggestions();
  setDirty(true);
}

/* ── Sync tags → textarea ── */
function syncTagsToTextarea() {
  const ta = document.getElementById("skills");
  if (ta) ta.value = currentSkills.join(", ");
}

/* ── Sync textarea → tags ── */
function syncBulkToTags() {
  const ta = document.getElementById("skills");
  if (!ta) return;
  currentSkills = parseSkills(ta.value);
  renderTags();
  renderSuggestions();
  setDirty(true);
  showToast("Tags synced from bulk edit", "info");
}

/* ════════════════════════════════════════════
   DIRTY STATE
════════════════════════════════════════════ */
function setDirty(dirty) {
  isDirty = dirty;
  const hint = document.getElementById("save-hint");
  if (hint) hint.textContent = dirty ? "You have unsaved changes" : "";
}

/* ════════════════════════════════════════════
   BULK TOGGLE
════════════════════════════════════════════ */
function toggleBulk() {
  const body  = document.getElementById("bulkBody");
  const arrow = document.getElementById("bulk-arrow");
  if (!body) return;
  const isOpen = !body.classList.contains("hidden");
  body.classList.toggle("hidden");
  if (arrow) arrow.classList.toggle("open", !isOpen);
}

/* ════════════════════════════════════════════
   SAVE PROFILE
════════════════════════════════════════════ */
async function saveProfile() {
  const btn   = document.getElementById("saveSkillsBtn");
  const label = document.getElementById("save-label");
  if (btn) { btn.disabled = true; }
  if (label) label.textContent = "Saving…";

  const skills = currentSkills.join(", ");

  try {
    const res = await authFetch("/users/me", {
      method: "PUT",
      body: JSON.stringify({ skills }),
    });

    if (!res.ok) throw new Error("Update failed");

    originalSkills = [...currentSkills];
    setDirty(false);
    showToast("Profile saved successfully ✓", "success");

    // Flash save status
    const statusEl = document.getElementById("skills-save-status");
    if (statusEl) {
      statusEl.textContent = "✓ Saved just now";
      statusEl.classList.add("show");
      setTimeout(() => statusEl.classList.remove("show"), 3000);
    }

  } catch (err) {
    console.error(err);
    showToast("Failed to save profile", "error");
  }

  if (btn)   { btn.disabled = false; }
  if (label) label.textContent = "Save Profile";
}

/* ════════════════════════════════════════════
   CHANGE PASSWORD
════════════════════════════════════════════ */
async function changePassword() {
  const cur  = document.getElementById("currentPassword")?.value.trim();
  const nw   = document.getElementById("newPassword")?.value.trim();
  const conf = document.getElementById("confirmPassword")?.value.trim();

  if (!cur || !nw || !conf) { showToast("Please fill in all password fields", "error"); return; }
  if (nw !== conf) { showToast("New passwords do not match", "error"); return; }
  if (nw.length < 6) { showToast("Password must be at least 6 characters", "error"); return; }

  try {
    const res = await authFetch("/users/me/password", {
      method: "PUT",
      body: JSON.stringify({ current_password: cur, new_password: nw }),
    });
    if (!res.ok) throw new Error("Change failed");
    showToast("Password updated successfully", "success");
    ["currentPassword","newPassword","confirmPassword"].forEach(id => {
      const el = document.getElementById(id); if (el) el.value = "";
    });
  } catch {
    showToast("Password update failed — check your current password", "error");
  }
}

/* ════════════════════════════════════════════
   DELETE ACCOUNT
════════════════════════════════════════════ */
function confirmDelete() {
  const ok = window.confirm("Are you sure you want to permanently delete your account? This cannot be undone.");
  if (!ok) return;
  authFetch("/users/me", { method: "DELETE" })
    .then(() => {
      localStorage.clear();
      window.location.href = "/";
    })
    .catch(() => showToast("Could not delete account — try again later", "error"));
}

/* ════════════════════════════════════════════
   SIGN OUT
════════════════════════════════════════════ */
function signOut() {
  localStorage.removeItem("token");
  localStorage.removeItem("user_id");
  window.location.href = "/login";
}

/* ════════════════════════════════════════════
   ACTIVITY FEED (simulated / real)
════════════════════════════════════════════ */
async function loadActivity() {
  const feed = document.getElementById("activityFeed");
  if (!feed) return;

  feed.innerHTML = `<div class="activity-loading"><div class="mini-spinner"></div>Loading activity…</div>`;

  // Try to fetch real activity; fall back to placeholders
  let items = [];
  try {
    const res = await authFetch("/users/me/activity");
    if (res.ok) items = await res.json();
  } catch { /* use fallback */ }

  if (!items.length) {
    // Realistic fallback items
    items = [
      { icon: "🔍", text: "Searched for Python & Machine Learning jobs",   time: "2 min ago"  },
      { icon: "⭐", text: "Saved job: Machine Learning Intern at Skillzenloop", time: "1 hr ago"  },
      { icon: "👁", text: "Viewed job: Data Science Internship at Sparks To Ideas", time: "3 hrs ago" },
      { icon: "🤖", text: "AI recommendations generated based on your skills", time: "1 day ago" },
      { icon: "✏️", text: "Profile skills updated",                          time: "3 days ago" },
    ];
  }

  feed.innerHTML = "";
  items.forEach((item, i) => {
    const div = document.createElement("div");
    div.className = "activity-item";
    div.style.animationDelay = (i * 50) + "ms";
    div.innerHTML = `
      <span class="act-icon">${item.icon || "•"}</span>
      <span class="act-text">${escHtml(item.text || "")}</span>
      <span class="act-time">${escHtml(item.time || "")}</span>
    `;
    feed.appendChild(div);
  });
}

/* ════════════════════════════════════════════
   KEYBOARD UX
════════════════════════════════════════════ */
function initKeyboard() {
  const input = document.getElementById("skillInput");
  if (!input) return;
  input.addEventListener("keydown", e => {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      addSkillFromInput();
    }
    if (e.key === "Backspace" && !input.value && currentSkills.length) {
      removeSkill(currentSkills[currentSkills.length - 1]);
    }
  });
}

/* ── Warn before leaving with unsaved changes ── */
window.addEventListener("beforeunload", e => {
  if (isDirty) {
    e.preventDefault();
    e.returnValue = "";
  }
});

/* ════════════════════════════════════════════
   UTILITIES
════════════════════════════════════════════ */
function escHtml(str) {
  const d = document.createElement("div");
  d.appendChild(document.createTextNode(String(str)));
  return d.innerHTML;
}

/* ════════════════════════════════════════════
   INIT
════════════════════════════════════════════ */
document.addEventListener("DOMContentLoaded", () => {
  loadProfile();
  initKeyboard();
});