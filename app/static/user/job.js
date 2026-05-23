const params = new URLSearchParams(window.location.search);
const jobId  = params.get("id");
let currentJob = null;

async function loadJob() {
  if (!jobId) {
    document.querySelector(".detail-card").innerHTML = `
      <div class="empty-state" style="padding: 60px;">
        <div class="empty-icon">😕</div>
        <h3>Job not found</h3>
        <p>This job listing may have been removed.</p>
      </div>`;
    return;
  }

  try {
    const res = await fetch(`/jobs/${jobId}`);
    if (!res.ok) throw new Error("Not found");
    const job = await res.json();

    document.title = `${job.title} — JobAI`;

    document.getElementById("title").textContent = job.title;
    document.getElementById("company-name").textContent = job.company || "Unknown Company";

    // Company logo emoji based on first letter
    const logoEl = document.getElementById("company-logo");
    if (logoEl) {
      const initials = (job.company || "?")[0].toUpperCase();
      logoEl.textContent = initials;
      logoEl.style.fontFamily = "'Syne', sans-serif";
      logoEl.style.fontWeight = "800";
      logoEl.style.fontSize   = "26px";
    }

    // Skills
    const skillsHTML = (job.skills || "")
      .split(",")
      .filter(Boolean)
      .map(s => `<span class="skill-tag">${s.trim()}</span>`)
      .join("");
    document.getElementById("skills").innerHTML = skillsHTML || "<span style='color:var(--text-muted);font-size:13px;'>No skills listed</span>";

    // Description
    const cleanedDescription = (job.description || "No description available.")
      .replace(/show more/gi, "")
      .replace(/show less/gi, "")
      .trim();
    document.getElementById("description").textContent = cleanedDescription;

    currentJob = job;

    // Apply button
    const applyBtn = document.getElementById("applyBtn");
    if (applyBtn) {
      if (job.source_url) {
        applyBtn.onclick = async () => {
          try {
            const userId = localStorage.getItem("user_id");
            if (userId) {
              await fetch(`/jobs/apply/${job.id}?user_id=${userId}`, {
                method: "POST"
              });
            }
          } catch {
            // ignore tracking failures
          }
          window.open(job.source_url, "_blank");
        };
      } else {
        applyBtn.textContent = "No Apply Link";
        applyBtn.disabled    = true;
        applyBtn.style.opacity = "0.5";
      }
    }

  } catch (err) {
    console.error(err);
    document.getElementById("title").textContent = "Could not load job";
    document.getElementById("description").textContent = "Please go back and try again.";
  }
}

loadJob();