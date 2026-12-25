let currentUserId = localStorage.getItem("user_id");
let offset = 0;
const limit = 5;
let lastMode = "search";

document.addEventListener("DOMContentLoaded", () => {
  navigate("home");
  loadJobGuider();
});

/* ── UI helpers ── */

function setStatus(text) {
  const pill   = document.getElementById("status");
  const label  = document.getElementById("status-text");
  if (!pill || !label) return;
  if (text) {
    label.textContent = text;
    pill.style.display = "inline-flex";
  } else {
    pill.style.display = "none";
  }
}

function showLoader(show) {
  const el = document.getElementById("loader");
  if (el) el.classList.toggle("hidden", !show);
}

function showToast(msg, icon = "✓") {
  const toast     = document.getElementById("toast");
  const toastText = document.getElementById("toast-text");
  const toastIcon = toast?.querySelector(".toast-icon");
  if (!toast) return;

  if (toastText) toastText.textContent = msg;
  if (toastIcon) toastIcon.textContent = icon;

  toast.classList.add("show");
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => toast.classList.remove("show"), 2500);
}

/* ── Job loading ── */

async function loadJobs() {
  const skills   = document.getElementById("skills").value.trim();
  const container = document.getElementById("jobs");

  container.innerHTML = "";
  showLoader(true);
  setStatus("Finding personalized recommendations…");

  try {
    const userId = localStorage.getItem("user_id");

  if (!userId) {
    showToast("Please login first", "✕");
    window.location.href = "/login";
    return;
  }

  currentUserId = userId;

    const res  = await authFetch(`/users/recommend?user_id=${currentUserId}`);
    const jobs = await res.json();

    lastMode = "recommend";
    offset   = 0;
    displayJobs(jobs, true);
    setStatus(`Showing ${jobs.length} recommended jobs`);

  } catch (err) {
    console.error(err);
    showToast("Something went wrong", "✕");
  }

  showLoader(false);
}

function displayJobs(jobs, reset = false) {
  const container  = document.getElementById("jobs");
  const pagination = document.querySelector(".pagination");

  if (reset) container.innerHTML = "";

  if (!jobs.length && reset) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">🔍</div>
        <h3>No jobs found</h3>
        <p>Try different skills or broaden your search filters.</p>
      </div>`;
    if (pagination) pagination.style.display = "none";
    return;
  }

  if (!jobs.length) {
    if (pagination) pagination.style.display = "none";
    return;
  }

  jobs.forEach((job, i) => {
    const card = document.createElement("div");
    card.className = "job-card";
    card.style.animationDelay = `${i * 60}ms`;

    const skillTags = (job.skills || "")
      .split(",")
      .filter(Boolean)
      .map(s => `<span class="skill-tag">${s.trim()}</span>`)
      .join("");

    // Remove static "show more/show less" artifacts picked up by scrapers
    let cleanedSummary = (job.summary || "")
      .replace(/show more/gi, "")
      .replace(/show less/gi, "")
      .trim();

    const logoHTML = job.image_url
      ? `<img src="${job.image_url}" class="job-logo" alt="${job.title}" onerror="replaceBrokenLogo(this)">`
      : `<div class="job-logo-fallback">💼</div>`;

    card.innerHTML = `
      ${logoHTML}
      <div class="job-content">
        <div class="job-header">
          <h3 class="job-title">${job.title}</h3>
          <span class="job-badge badge-new">New</span>
        </div>
        <div class="job-meta">
          <span class="job-company">🏢 ${job.company || "Company"}</span>
          <span class="job-badge badge-remote">Remote</span>
          <span class="job-score">⭐ ${job.score || 0}</span>
        </div>
        
        <div class="skills-row">${skillTags}</div>
        <p class="job-summary">${cleanedSummary}</p>
        <div class="actions">
          <button class="btn btn-view btn-sm" onclick="viewJob(${job.id})">👁 View Details</button>
          <button class="btn btn-apply btn-sm" onclick="applyJob('${job.source_url}', ${job.id})">🚀 Apply</button>
          <button class="btn btn-save btn-sm" onclick="saveJob(${job.id})">⭐ Save</button>
        </div>
      </div>
    `;
    card.className = job.score > 70 ? "job-card high-score" : "job-card";

    container.appendChild(card);
  });

  if (pagination) {
    // Use >= to handle cases where backends don't strictly enforce limits or batch sizes differ
    pagination.style.display = jobs.length >= limit ? "block" : "none";
  }
}

function replaceBrokenLogo(img) {
  const fallback = document.createElement("div");
  fallback.className = "job-logo-fallback";
  fallback.textContent = "💼";
  img.replaceWith(fallback);
}

async function viewJob(jobId) {
  await fetch(`/jobs/click/${jobId}?user_id=${currentUserId}`, { method: "POST" }).catch(() => {});
  window.location.href = `/job?id=${jobId}`;
}

async function applyJob(url, jobId) {
  if (!url || url === "undefined") {
    showToast("No apply link available", "✕");
    return;
  }

  showToast("Processing application...", "⏳");

  try {
    if (currentUserId && jobId) {
      await fetch(`/jobs/apply/${jobId}?user_id=${currentUserId}`, {
        method: "POST"
      });
    }
  } catch (err) {
    console.warn("Tracking failed");
  }

  showToast("Redirecting to apply...", "🚀");

  setTimeout(() => {
    window.open(url, "_blank");
  }, 600);
}

async function searchJobs() {
  offset   = 0;
  lastMode = "search";

  const skills   = document.getElementById("skills").value.trim();
  const category = document.getElementById("category").value;
  const sort     = document.getElementById("sort").value;

  showLoader(true);
  setStatus("Searching jobs…");
  document.getElementById("jobs").innerHTML = "";

  try {
    const res  = await fetch(`/jobs/search?skills=${skills}&category=${category}&sort_by=${sort}&limit=${limit}&offset=${offset}`);
    const jobs = await res.json();
    displayJobs(jobs, true);
    setStatus(`Showing ${jobs.length} result${jobs.length !== 1 ? "s" : ""}`);
  } catch (err) {
    showToast("Search failed", "✕");
  }

  showLoader(false);
}

async function saveJob(jobId) {
  currentUserId = localStorage.getItem("user_id");
  if (!currentUserId) {
    showToast("Please login first to save jobs", "ℹ");
    window.location.href = "/login";
    return;
  }

  try {
    await fetch(`/jobs/save/${jobId}?user_id=${currentUserId}`, { method: "POST" });
    showToast("Job saved! ⭐");
  } catch {
    showToast("Could not save job", "✕");
  }
}

async function loadSavedJobs() {
  currentUserId = localStorage.getItem("user_id");
  if (!currentUserId) {
    showToast("Please login first to view saved jobs", "ℹ");
    window.location.href = "/login";
    return;
  }

  showLoader(true);
  setStatus("Loading saved jobs…");
  document.getElementById("jobs").innerHTML = "";

  try {
    const res  = await fetch(`/jobs/saved/${currentUserId}`);
    const jobs = await res.json();
    lastMode   = "saved";
    offset     = 0;
    displayJobs(jobs, true);
    setStatus(`${jobs.length} saved job${jobs.length !== 1 ? "s" : ""}`);
  } catch {
    showToast("Could not load saved jobs", "✕");
  }

  showLoader(false);
}

let isFetchingMore = false;

async function loadMore() {
  // Prevent multiple concurrent requests if the user double-taps on mobile
  if (isFetchingMore) return;
  isFetchingMore = true;

  offset += limit;

  // Safely get elements (mobile views often hide or unmount these inputs)
  const skillsEl   = document.getElementById("skills");
  const categoryEl = document.getElementById("category");
  const sortEl     = document.getElementById("sort");

  const skills   = skillsEl ? skillsEl.value.trim() : "";
  const category = categoryEl ? categoryEl.value : "";
  const sort     = sortEl ? sortEl.value : "";

  let url = "";
  if (lastMode === "search")    url = `/jobs/search?skills=${skills}&category=${category}&sort_by=${sort}&limit=${limit}&offset=${offset}`;
  else if (lastMode === "recommend") url = `/jobs/recommend/${currentUserId}?limit=${limit}&offset=${offset}`;
  else if (lastMode === "saved")     url = `/jobs/saved/${currentUserId}?limit=${limit}&offset=${offset}`;

  try {
    // Optional: give visual loading feedback on the button
    const paginationBtn = document.querySelector(".pagination button");
    const originalText = paginationBtn ? paginationBtn.textContent : "Load More";
    if (paginationBtn) paginationBtn.textContent = "Loading...";

    const res  = await fetch(url);
    const jobs = await res.json();
    displayJobs(jobs);
    
    if (paginationBtn) paginationBtn.textContent = originalText;
  } catch {
    showToast("Could not load more jobs", "✕");
  } finally {
    isFetchingMore = false;
    
    // Fallback reset for button text in case of error
    const paginationBtn = document.querySelector(".pagination button");
    if (paginationBtn && paginationBtn.textContent === "Loading...") paginationBtn.textContent = "Load More";
  }
}

/* ── Enter key triggers search ── */
document.addEventListener("DOMContentLoaded", () => {
  const skillsInput = document.getElementById("skills");

  if (skillsInput) {
    skillsInput.addEventListener("keydown", e => {
      if (e.key === "Enter") {
        searchJobs();
      }
    });
  }

  // Load AI Career Guidance
  loadJobGuider();
});

async function loadRecommended() {
  const userId = localStorage.getItem("user_id");

  if (!userId) {
    showToast("Login required", "✕");
    window.location.href = "/login";
    return;
  }

  showLoader(true);
  setStatus("Fetching best jobs for you...");

  try {
    const res = await authFetch(`/users/recommend?user_id=${userId}`);
    const jobs = await res.json();

    displayJobs(jobs, true);

    setStatus(`Showing ${jobs.length} recommended jobs`);
  } catch {
    showToast("Failed to load recommendations", "✕");
  }

  showLoader(false);
}


function navigate(mode) {
  document.querySelectorAll(".nav-btn").forEach(btn =>
    btn.classList.remove("active")
  );

  event.target.classList.add("active");

  if (mode === "home") {
    setStatus("Browse jobs");
    document.getElementById("jobs").innerHTML = "";
  }

  if (mode === "recommend") {
    loadRecommended();
  }

  if (mode === "saved") {
    loadSavedJobs();
  }
}

async function login() {
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    const res = await fetch("/users/login", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({ email, password })
    });

    const data = await res.json();

    if (data.token) {
        localStorage.setItem("token", data.token);
        localStorage.setItem("user_id", data.user_id);

        window.location.href = "/";
    } else {
        alert("Login failed");
    }
}

function authFetch(url, options = {}) {
  const token = localStorage.getItem("token");

  return fetch(url, {
    ...options,
    headers: {
      ...(options.headers || {}),
      "Authorization": `Bearer ${token}`
    }
  });
}


async function loadJobGuider() {
  const token = localStorage.getItem("token");
  const card = document.getElementById("jobGuiderCard");
  console.log("loadJobGuider called");

  if (!card) return;

  if (!token) {
    card.innerHTML = `
      <h3>AI Career Guidance</h3>
      <p>Please sign in to receive personalized career insights.</p>
    `;
    return;
  }

  try {
    const res = await authFetch("/users/job-guider");

    if (!res.ok) {
      throw new Error("Failed to load guidance");
    }

    const data = await res.json();
    const summary = data.summary;

    if (!summary) {
        card.innerHTML = "<h3>🧠 AI Career Guidance</h3><p>Complete your profile to get AI insights.</p>";
        return;
    }

    let alertsHTML = "";
    if (data.alerts && data.alerts.length > 0) {
      alertsHTML = data.alerts.map(alert => `
        <div class="guide-alert">
          <span class="guide-alert-icon">${alert.icon}</span>
          <span class="guide-alert-message">${alert.message}</span>
        </div>
      `).join("");
    }

    const missingSkills = (summary.missing_skills || [])
      .map(skill => `<span class="guide-skill">${skill}</span>`)
      .join("");

    card.innerHTML = `
      <h3>🧠 AI Career Guidance</h3>

      <p class="guide-headline">${summary.headline}</p>

      ${alertsHTML ? `<div class="guide-alerts">${alertsHTML}</div>` : ""}

      ${
        summary.missing_skills && summary.missing_skills.length
          ? `
            <div class="guide-section">
              <h4>Skills to Learn Next</h4>
              <div class="guide-skills">${missingSkills}</div>
            </div>
          `
          : ""
      }

      <div class="guide-section">
        <h4>Recommended Action</h4>
        <p>${summary.action}</p>
      </div>
    `;
  } catch (err) {
    console.error(err);

    card.innerHTML = `
      <h3>🧠 AI Career Guidance</h3>
      <p>Unable to load guidance right now.</p>
    `;
  }
}

function renderAuthNav() {
  const authNav = document.getElementById("authNav");
  if (!authNav) return;

  const token = localStorage.getItem("token");


  if (token) {
    authNav.innerHTML = `
      <a href="/profile" class="nav-btn auth-btn profile-btn"><span class="btn-icon">👤</span> Profile</a>
      <button class="nav-btn auth-btn saved-btn" onclick="navigate('saved')"><span class="btn-icon">❤️</span> Saved Jobs</button>
      <button class="nav-btn auth-btn logout-btn" onclick="logout()">
        <span class="btn-icon">🚪</span> Logout
      </button>
    `;
  } else {
    authNav.innerHTML = `
      <a href="/login" class="nav-btn auth-btn">Sign In</a>
      <a href="/signup" class="nav-btn auth-btn primary">Sign Up</a>
    `;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  renderAuthNav();
  loadJobGuider();
  loadJobs();
});

function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("user_id");

  showToast("Logged out successfully", "👋");

  setTimeout(() => {
    window.location.href = "/";
  }, 500);
}
