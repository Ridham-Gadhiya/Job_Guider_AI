const params = new URLSearchParams(window.location.search);
const jobId  = params.get("id");
let currentJob = null;

function escapeHTML(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function cleanJobText(value) {
  return String(value || "")
    .replace(/show more/gi, "")
    .replace(/show less/gi, "")
    .replace(/\r/g, "")
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function splitList(value) {
  return String(value || "")
    .split(/,|\n|;|\u2022| - /)
    .map(item => item.trim())
    .filter(Boolean);
}

function extractLabeledValue(text, labels) {
  const escapedLabels = labels.map(label => label.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const pattern = new RegExp(
    `(?:^|\\n)\\s*(?:${escapedLabels.join("|")})\\s*[:\\-]\\s*([^\\n]+)`,
    "i"
  );
  const match = cleanJobText(text).match(pattern);
  if (match) return match[1].trim();

  return extractLabeledBlock(text, labels);
}

function extractLabeledBlock(text, labels) {
  const lines = cleanJobText(text).split("\n");
  const labelPattern = new RegExp(`^\\s*(?:${labels.map(label => label.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})\\s*[:\\-]?\\s*(.*)$`, "i");
  const nextLabelPattern = /^\s*[A-Za-z][A-Za-z &/()]{1,42}\s*[:\-]\s*/;

  for (let i = 0; i < lines.length; i += 1) {
    const match = lines[i].match(labelPattern);
    if (!match) continue;

    const collected = [];
    if (match[1]) collected.push(match[1].trim());

    for (let j = i + 1; j < lines.length; j += 1) {
      const line = lines[j].trim();
      if (!line) break;
      if (nextLabelPattern.test(line)) break;
      collected.push(line.replace(/^[-*]\s*/, ""));
    }

    return collected.join(", ").trim();
  }

  return "";
}

function inferJobType(job, description) {
  const directType = job.category || extractLabeledValue(description, [
    "job type",
    "employment type",
    "work type",
    "type"
  ]);

  if (directType) return directType;

  const text = `${job.title || ""} ${description || ""}`.toLowerCase();
  if (text.includes("internship") || text.includes("intern ")) return "Internship";
  if (text.includes("full time") || text.includes("full-time")) return "Full-time";
  if (text.includes("part time") || text.includes("part-time")) return "Part-time";
  if (text.includes("contract")) return "Contract";
  if (text.includes("freelance")) return "Freelance";
  if (text.includes("remote")) return "Remote";
  if (text.includes("hybrid")) return "Hybrid";
  return "Not specified";
}

function buildSummaryBullets(job, description) {
  const source = cleanJobText(job.summary || description);
  const sentences = source
    .split(/(?<=[.!?])\s+|\n+/)
    .map(sentence => sentence.trim())
    .filter(sentence => sentence.length > 24);

  const bullets = sentences.slice(0, 4);
  if (bullets.length) return bullets;

  return [
    "Review the full role details and match them against your strongest skills.",
    "Check location, compensation, and work type before applying."
  ];
}

function buildOverview(job, description) {
  const compensation = job.salary || extractLabeledValue(description, [
    "salary",
    "stipend",
    "ctc",
    "pay",
    "compensation"
  ]) || "Not disclosed";
  const location = job.location || extractLabeledValue(description, ["location", "job location"]) || "Not specified";
  const jobType = inferJobType(job, description);
  const skillsCount = splitList(job.skills).length;

  const items = [
    { label: "Location", value: location, icon: "📍" },
    { label: "Salary / Stipend", value: compensation, icon: "💰" },
    { label: "Type", value: jobType, icon: "🧭" },
    { label: "Skills Found", value: skillsCount ? `${skillsCount} listed` : "Not listed", icon: "✨" }
  ];

  return items.map(item => `
    <div class="overview-item">
      <span class="overview-icon">${item.icon}</span>
      <span class="overview-label">${escapeHTML(item.label)}</span>
      <strong>${escapeHTML(item.value)}</strong>
    </div>
  `).join("");
}

function buildDetailSections(job, description) {
  const companyDescription = extractLabeledValue(description, [
    "company description",
    "about company",
    "about the company",
    "company profile"
  ]);
  const roleDescription = extractLabeledValue(description, [
    "job description",
    "role description",
    "description",
    "about the role"
  ]);
  const labeledSkills = extractLabeledValue(description, [
    "skills",
    "required skills",
    "key skills",
    "requirements"
  ]);
  const labeledLocation = job.location || extractLabeledValue(description, ["location", "job location"]);
  const labeledCompensation = job.salary || extractLabeledValue(description, [
    "salary",
    "stipend",
    "ctc",
    "pay",
    "compensation"
  ]);
  const labeledType = inferJobType(job, description);

  const sections = [
    { title: "Company Description", value: companyDescription },
    { title: "Role Description", value: roleDescription },
    { title: "Skills Mentioned", value: labeledSkills || splitList(job.skills).join(", ") },
    { title: "Location", value: labeledLocation },
    { title: "Salary / Stipend", value: labeledCompensation },
    { title: "Work Type", value: labeledType !== "Not specified" ? labeledType : "" }
  ].filter(section => section.value);

  if (!sections.length) return "";

  return `
    <div class="detail-section">
      <div class="detail-section-title">Extracted Details</div>
      <div class="extracted-grid">
        ${sections.map(section => `
          <div class="extracted-item">
            <span>${escapeHTML(section.title)}</span>
            <p>${escapeHTML(section.value)}</p>
          </div>
        `).join("")}
      </div>
    </div>
  `;
}

function renderDescription(text) {
  const paragraphs = cleanJobText(text || "No description available.")
    .split(/\n{2,}/)
    .map(paragraph => paragraph.trim())
    .filter(Boolean);

  return paragraphs.map(paragraph => `<p>${escapeHTML(paragraph)}</p>`).join("");
}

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

    const cleanedDescription = cleanJobText(job.description || job.clean_description || "No description available.");

    document.getElementById("job-overview").innerHTML = buildOverview(job, cleanedDescription);
    document.getElementById("premium-summary").innerHTML = `
      <ul>
        ${buildSummaryBullets(job, cleanedDescription).map(item => `<li>${escapeHTML(item)}</li>`).join("")}
      </ul>
    `;
    document.getElementById("description-sections").innerHTML = buildDetailSections(job, cleanedDescription);

    // Skills
    const skillsHTML = (job.skills || "")
      .split(",")
      .filter(Boolean)
      .map(s => `<span class="skill-tag">${escapeHTML(s.trim())}</span>`)
      .join("");
    document.getElementById("skills").innerHTML = skillsHTML || "<span style='color:var(--text-muted);font-size:13px;'>No skills listed</span>";

    // Description
    document.getElementById("description").innerHTML = renderDescription(cleanedDescription);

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
