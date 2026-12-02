const PROFILE_STORAGE_KEY = "scholarmate_student_profile_v1";

const INTEREST_LABELS = {
  merit: "Merit-Based",
  need: "Need-Based",
  stem: "STEM & Tech",
  research: "Research / Graduate",
};

const EDU_LABELS = {
  intermediate: "Intermediate / HSSC",
  undergraduate: "Undergraduate / BS",
  masters: "Master's / MS / MPhil",
  phd: "PhD / Doctoral",
};

const state = {
  activeView: "dashboard",
  profile: loadStoredProfile(),
  isEditingProfile: false,
  latestMatchData: null,
  scholarshipsList: [],
  activeScholarshipId: "",
  aiMode: "mock",
};

function defaultProfile() {
  return {
    full_name: "",
    email: "",
    education_level: "",
    degree_program: "",
    university: "",
    cgpa: null,
    marks_percentage: null,
    city: "",
    scholarship_interests: [],
    has_need_context: null,
    career_goal: "",
  };
}

function loadStoredProfile() {
  try {
    const raw = localStorage.getItem(PROFILE_STORAGE_KEY);
    if (!raw) return defaultProfile();
    const parsed = JSON.parse(raw);
    return { ...defaultProfile(), ...parsed };
  } catch {
    return defaultProfile();
  }
}

function saveProfileToStorage(profile) {
  localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(profile));
}

function calculateCompletion(profile) {
  const checks = [
    Boolean(profile.full_name && profile.full_name.trim()),
    Boolean(profile.education_level),
    Boolean(profile.degree_program && profile.degree_program.trim()),
    Boolean(profile.university && profile.university.trim()),
    profile.cgpa !== null || profile.marks_percentage !== null,
    Boolean(profile.city && profile.city.trim()),
    Array.isArray(profile.scholarship_interests) && profile.scholarship_interests.length > 0,
  ];
  const completed = checks.filter(Boolean).length;
  const pct = Math.round((completed / checks.length) * 100);
  return { completed, total: checks.length, pct };
}

function hasSavedProfile(profile) {
  return Boolean(profile.full_name && profile.education_level && profile.city);
}

function toBackendProfilePayload(profile) {
  const interests = Array.isArray(profile.scholarship_interests)
    ? profile.scholarship_interests
    : [];
  const preferredType = interests.length === 1 ? interests[0] : "any";

  return {
    education_level: profile.education_level || null,
    degree_program: profile.degree_program || null,
    cgpa: profile.cgpa !== null && profile.cgpa !== "" ? Number(profile.cgpa) : null,
    marks_percentage:
      profile.marks_percentage !== null && profile.marks_percentage !== ""
        ? Number(profile.marks_percentage)
        : null,
    city: profile.city || null,
    preferred_type: preferredType,
    has_need_context: profile.has_need_context,
    career_goal: profile.career_goal || null,
  };
}

function formatModeLabel(mode) {
  if (mode === "vertex") return "AI Mode: Vertex AI";
  if (mode === "mock_fallback") return "AI Mode: Mock (Vertex Fallback)";
  return "AI Mode: Mock (Local Test)";
}

function formatStatusLabel(status) {
  if (status === "eligible") return "Eligible";
  if (status === "needs_info") return "Needs Info";
  return "Not Eligible";
}

function getInitials(name) {
  const parts = (name || "").trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "SM";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

/* Navigation */
function setActiveView(viewName) {
  const validViews = ["dashboard", "finder", "profile", "assistant"];
  const target = validViews.includes(viewName) ? viewName : "dashboard";
  state.activeView = target;

  document.querySelectorAll(".view-panel").forEach((panel) => {
    panel.classList.toggle("hidden", panel.id !== `view-${target}`);
  });
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === target);
  });

  const navLinks = document.getElementById("main-nav");
  const menuBtn = document.getElementById("mobile-menu-btn");
  navLinks.classList.remove("open");
  menuBtn.setAttribute("aria-expanded", "false");

  if (target === "finder" && !state.latestMatchData) {
    refreshMatches();
  }
}

/* Profile Form & Summary */
function populateProfileForm(profile) {
  document.getElementById("full_name").value = profile.full_name || "";
  document.getElementById("email").value = profile.email || "";
  document.getElementById("education_level").value = profile.education_level || "";
  document.getElementById("degree_program").value = profile.degree_program || "";
  document.getElementById("university").value = profile.university || "";
  document.getElementById("city").value = profile.city || "";
  document.getElementById("cgpa").value = profile.cgpa ?? "";
  document.getElementById("marks_percentage").value = profile.marks_percentage ?? "";
  document.getElementById("career_goal").value = profile.career_goal || "";
  document.getElementById("has_need_context").value =
    profile.has_need_context === null || profile.has_need_context === undefined
      ? ""
      : String(profile.has_need_context);

  const selected = new Set(profile.scholarship_interests || []);
  document.querySelectorAll('input[name="scholarship_interests"]').forEach((cb) => {
    cb.checked = selected.has(cb.value);
  });
}

function setProfileEditing(editing) {
  state.isEditingProfile = editing;
  const form = document.getElementById("profile-form");
  form.querySelectorAll("input, select, textarea").forEach((el) => {
    el.disabled = !editing;
  });
  document.getElementById("save-profile-btn").classList.toggle("hidden", !editing);
  document
    .getElementById("cancel-edit-btn")
    .classList.toggle("hidden", !editing || !hasSavedProfile(state.profile));
  document.getElementById("profile-edit-state").textContent = editing ? "Editing" : "Saved";
}

function clearValidationErrors() {
  document.querySelectorAll(".field-error").forEach((el) => {
    el.textContent = "";
  });
}

function readAndValidateProfileForm() {
  clearValidationErrors();
  let valid = true;

  const fullName = document.getElementById("full_name").value.trim();
  const email = document.getElementById("email").value.trim();
  const edu = document.getElementById("education_level").value;
  const program = document.getElementById("degree_program").value.trim();
  const university = document.getElementById("university").value.trim();
  const city = document.getElementById("city").value.trim();
  const cgpaRaw = document.getElementById("cgpa").value.trim();
  const marksRaw = document.getElementById("marks_percentage").value.trim();
  const needRaw = document.getElementById("has_need_context").value;
  const goal = document.getElementById("career_goal").value.trim();
  const interests = Array.from(
    document.querySelectorAll('input[name="scholarship_interests"]:checked')
  ).map((cb) => cb.value);

  if (fullName.length < 2) {
    document.getElementById("err-full_name").textContent = "Please enter your full name (at least 2 characters).";
    valid = false;
  }
  if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    document.getElementById("err-email").textContent = "Please enter a valid email address or leave blank.";
    valid = false;
  }
  if (!edu) {
    document.getElementById("err-education_level").textContent = "Select your current education level.";
    valid = false;
  }
  if (program.length < 2) {
    document.getElementById("err-degree_program").textContent = "Enter your degree or program of study.";
    valid = false;
  }
  if (university.length < 2) {
    document.getElementById("err-university").textContent = "Enter your university or college name.";
    valid = false;
  }
  if (city.length < 2) {
    document.getElementById("err-city").textContent = "Enter your city in Pakistan.";
    valid = false;
  }

  const cgpa = cgpaRaw ? Number(cgpaRaw) : null;
  const marks = marksRaw ? Number(marksRaw) : null;
  if (cgpa === null && marks === null) {
    document.getElementById("err-score").textContent = "Provide at least your CGPA (0-4.0) or percentage marks (0-100%).";
    valid = false;
  } else if (cgpa !== null && (Number.isNaN(cgpa) || cgpa < 0 || cgpa > 4)) {
    document.getElementById("err-score").textContent = "CGPA must be between 0.00 and 4.00.";
    valid = false;
  } else if (marks !== null && (Number.isNaN(marks) || marks < 0 || marks > 100)) {
    document.getElementById("err-score").textContent = "Percentage marks must be between 0 and 100.";
    valid = false;
  }

  if (interests.length === 0) {
    document.getElementById("err-interests").textContent = "Select at least one scholarship interest.";
    valid = false;
  }

  if (!valid) return null;

  return {
    full_name: fullName,
    email,
    education_level: edu,
    degree_program: program,
    university,
    cgpa,
    marks_percentage: marks,
    city,
    scholarship_interests: interests,
    has_need_context: needRaw === "" ? null : needRaw === "true",
    career_goal: goal,
  };
}

function renderProfileSummary(profile) {
  const completion = calculateCompletion(profile);

  document.getElementById("summary-avatar").textContent = getInitials(profile.full_name);
  document.getElementById("summary-name").textContent = profile.full_name || "Guest Student";
  document.getElementById("summary-meta").textContent = profile.university
    ? `${profile.university}${profile.city ? ` • ${profile.city}` : ""}`
    : "Complete and save your profile";

  document.getElementById("profile-completion-badge").textContent = `${completion.pct}%`;
  document.getElementById("profile-completion-bar-profile").style.width = `${completion.pct}%`;

  document.getElementById("summary-edu").textContent =
    EDU_LABELS[profile.education_level] || "Not set";
  document.getElementById("summary-program").textContent = profile.degree_program || "Not set";
  document.getElementById("summary-university").textContent = profile.university || "Not set";

  let scoreText = "Not set";
  if (profile.cgpa !== null && profile.marks_percentage !== null) {
    scoreText = `CGPA ${Number(profile.cgpa).toFixed(2)} / ${Number(profile.marks_percentage).toFixed(1)}%`;
  } else if (profile.cgpa !== null) {
    scoreText = `CGPA ${Number(profile.cgpa).toFixed(2)} / 4.0`;
  } else if (profile.marks_percentage !== null) {
    scoreText = `${Number(profile.marks_percentage).toFixed(1)}%`;
  }
  document.getElementById("summary-score").textContent = scoreText;
  document.getElementById("summary-city").textContent = profile.city || "Not set";
  document.getElementById("summary-email").textContent = profile.email || "Optional";

  const interestsWrap = document.getElementById("summary-interests");
  interestsWrap.innerHTML = "";
  const interests = profile.scholarship_interests || [];
  if (interests.length === 0) {
    const empty = document.createElement("span");
    empty.className = "muted";
    empty.textContent = "None selected";
    interestsWrap.appendChild(empty);
  } else {
    interests.forEach((key) => {
      const badge = document.createElement("span");
      badge.className = "badge badge-teal-soft";
      badge.textContent = INTEREST_LABELS[key] || key;
      interestsWrap.appendChild(badge);
    });
  }

  renderFinderProfileStrip(profile);
}

function renderFinderProfileStrip(profile) {
  const strip = document.getElementById("finder-profile-summary");
  strip.innerHTML = "";
  const chips = [
    profile.full_name ? `Student: ${profile.full_name}` : "Student: Guest",
    `Level: ${EDU_LABELS[profile.education_level] || "Not set"}`,
    `Program: ${profile.degree_program || "Not set"}`,
    `City: ${profile.city || "Not set"}`,
    profile.cgpa !== null ? `CGPA: ${Number(profile.cgpa).toFixed(2)}` : null,
    profile.marks_percentage !== null ? `Marks: ${Number(profile.marks_percentage).toFixed(1)}%` : null,
  ].filter(Boolean);

  chips.forEach((text) => {
    const span = document.createElement("span");
    span.className = "badge badge-neutral";
    span.textContent = text;
    strip.appendChild(span);
  });
}

/* Dashboard */
function renderDashboard() {
  const profile = state.profile;
  const completion = calculateCompletion(profile);

  const welcomeTitle = document.getElementById("dash-welcome-title");
  const welcomeSub = document.getElementById("dash-welcome-subtitle");
  if (profile.full_name) {
    welcomeTitle.textContent = `Welcome back, ${profile.full_name}`;
    welcomeSub.textContent = profile.university
      ? `${EDU_LABELS[profile.education_level] || "Student"} in ${profile.degree_program || "your field"} at ${profile.university}.`
      : "Your saved profile is active for scholarship eligibility checks.";
  } else {
    welcomeTitle.textContent = "Welcome to ScholarMate AI";
    welcomeSub.textContent =
      "Set up your student profile to get personalized eligibility verification and application drafts.";
  }

  document.getElementById("dash-completion-pct").textContent = `${completion.pct}%`;
  document.getElementById("dash-completion-bar").style.width = `${completion.pct}%`;
  document.getElementById("dash-completion-note").textContent =
    completion.pct === 100
      ? `All ${completion.total} core profile details saved locally.`
      : `${completion.completed} of ${completion.total} core profile details completed.`;

  const matches = state.latestMatchData?.matches || [];
  const matchingCount = matches.filter((m) => m.eligibility.status !== "not_eligible").length;
  const eligibleCount = matches.filter((m) => m.eligibility.status === "eligible").length;

  document.getElementById("dash-match-count").textContent = String(matchingCount);
  document.getElementById("dash-eligible-count").textContent = String(eligibleCount);
  document.getElementById("dash-total-count").textContent = `of ${matches.length} curated`;

  const recList = document.getElementById("dash-recommended-list");
  recList.innerHTML = "";
  if (matches.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "No scholarships loaded yet.";
    recList.appendChild(empty);
    return;
  }

  matches.slice(0, 3).forEach((item) => {
    const row = document.createElement("div");
    row.className = "recommended-item";

    const left = document.createElement("div");
    const badges = document.createElement("div");
    badges.className = "match-badges";
    badges.appendChild(createBadge(formatStatusLabel(item.eligibility.status), `badge-${item.eligibility.status}`));
    if (item.is_demo) {
      badges.appendChild(createBadge("DEMO", "badge-demo"));
    }
    left.appendChild(badges);

    const h3 = document.createElement("h3");
    h3.textContent = item.name;
    left.appendChild(h3);

    const meta = document.createElement("p");
    meta.className = "meta-line";
    meta.textContent = `${item.provider} • Deadline: ${item.deadline}`;
    left.appendChild(meta);

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-secondary";
    btn.textContent = "Prepare Application";
    btn.addEventListener("click", () => openAssistantForScholarship(item.id));

    row.appendChild(left);
    row.appendChild(btn);
    recList.appendChild(row);
  });
}

/* Scholarship Finder */
function createBadge(text, className) {
  const span = document.createElement("span");
  span.className = `badge ${className}`;
  span.textContent = text;
  return span;
}

function appendRuleItem(listEl, text, className) {
  const li = document.createElement("li");
  li.className = className;
  li.textContent = text;
  listEl.appendChild(li);
}

function renderMatches(data) {
  document.getElementById("ai-mode-badge").textContent = formatModeLabel(data.ai_mode_used);

  const typeFilter = document.getElementById("finder-type-filter").value;
  const interests = state.profile.scholarship_interests || [];
  const filteredMatches = data.matches.filter((item) => {
    if (typeFilter !== "all" && item.scholarship_type !== typeFilter) return false;
    return true;
  });

  // Prioritize items matching student's multi-select interests while preserving deterministic status order
  filteredMatches.sort((a, b) => {
    const order = { eligible: 0, needs_info: 1, not_eligible: 2 };
    const statusDiff = order[a.eligibility.status] - order[b.eligibility.status];
    if (statusDiff !== 0) return statusDiff;
    const aPref = interests.includes(a.scholarship_type) ? 1 : 0;
    const bPref = interests.includes(b.scholarship_type) ? 1 : 0;
    if (aPref !== bPref) return bPref - aPref;
    return b.eligibility.score - a.eligibility.score;
  });

  document.getElementById("ai-notice").textContent =
    `${data.ai_notice} Showing ${filteredMatches.length} curated demo scholarship(s).`;

  const missingBox = document.getElementById("missing-questions-box");
  const missingList = document.getElementById("missing-questions-list");
  missingList.innerHTML = "";
  if (data.missing_profile_questions && data.missing_profile_questions.length > 0) {
    data.missing_profile_questions.forEach((question) => {
      const li = document.createElement("li");
      li.textContent = question;
      missingList.appendChild(li);
    });
    missingBox.classList.remove("hidden");
  } else {
    missingBox.classList.add("hidden");
  }

  const container = document.getElementById("matches-container");
  container.innerHTML = "";
  if (filteredMatches.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "No curated scholarships matched your filters. Try selecting 'All Categories' or clearing the search box.";
    container.appendChild(empty);
    return;
  }

  filteredMatches.forEach((item, index) => {
    const card = document.createElement("article");
    card.className = "match-card";

    const badges = document.createElement("div");
    badges.className = "match-badges";
    badges.appendChild(createBadge(`#${index + 1} Match`, "badge-neutral"));
    badges.appendChild(
      createBadge(
        `${formatStatusLabel(item.eligibility.status)} (${item.eligibility.score}/100)`,
        `badge-${item.eligibility.status}`
      )
    );
    if (interests.includes(item.scholarship_type)) {
      badges.appendChild(createBadge("Matches Interest", "badge-teal-soft"));
    }
    if (item.is_demo) {
      badges.appendChild(createBadge("SAMPLE / DEMO", "badge-demo"));
    }
    card.appendChild(badges);

    const title = document.createElement("h3");
    title.textContent = item.name;
    card.appendChild(title);

    const provider = document.createElement("p");
    provider.className = "meta-line";
    provider.textContent = `${item.provider} • Deadline: ${item.deadline}`;
    card.appendChild(provider);

    const summary = document.createElement("p");
    summary.className = "meta-line";
    summary.textContent = item.eligibility_summary;
    card.appendChild(summary);

    const aiBox = document.createElement("div");
    aiBox.className = "ai-box";
    aiBox.textContent = item.ai_explanation;
    card.appendChild(aiBox);

    const rules = document.createElement("ul");
    rules.className = "rule-list";
    item.eligibility.met_requirements.forEach((r) => appendRuleItem(rules, `✓ ${r}`, "met"));
    item.eligibility.unmet_requirements.forEach((r) => appendRuleItem(rules, `✗ ${r}`, "unmet"));
    item.eligibility.follow_up_questions.forEach((q) => appendRuleItem(rules, `? ${q}`, "missing"));
    card.appendChild(rules);

    const footer = document.createElement("div");
    footer.className = "match-footer";

    const srcLink = document.createElement("a");
    srcLink.className = "source-link";
    srcLink.href = item.source.url;
    srcLink.target = "_blank";
    srcLink.rel = "noopener noreferrer";
    srcLink.textContent = item.source.label;
    footer.appendChild(srcLink);

    const assistBtn = document.createElement("button");
    assistBtn.type = "button";
    assistBtn.className = "btn btn-primary";
    assistBtn.textContent = "Application Assistant";
    assistBtn.addEventListener("click", () => openAssistantForScholarship(item.id));
    footer.appendChild(assistBtn);

    card.appendChild(footer);
    container.appendChild(card);
  });
}

async function refreshMatches() {
  const query = document.getElementById("finder-search-input").value.trim() || null;
  try {
    const response = await fetch("/api/match", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        profile: toBackendProfilePayload(state.profile),
        search_query: query,
      }),
    });
    if (!response.ok) throw new Error(`Server returned ${response.status}`);
    const data = await response.json();
    state.latestMatchData = data;
    renderMatches(data);
    renderDashboard();
  } catch (err) {
    document.getElementById("ai-notice").textContent = `Could not evaluate matches: ${err.message}`;
  }
}

/* Application Assistant */
function populateScholarshipPicker(scholarships) {
  const select = document.getElementById("assistant-scholarship-select");
  select.innerHTML = "";
  scholarships.forEach((item) => {
    const opt = document.createElement("option");
    opt.value = item.id;
    opt.textContent = item.name;
    select.appendChild(opt);
  });
  if (scholarships.length > 0 && !state.activeScholarshipId) {
    state.activeScholarshipId = scholarships[0].id;
  }
  if (state.activeScholarshipId) {
    select.value = state.activeScholarshipId;
  }
}

function updateChecklistProgress() {
  const checklistEl = document.getElementById("checklist-items");
  const boxes = checklistEl.querySelectorAll('input[type="checkbox"]');
  const checked = Array.from(boxes).filter((b) => b.checked).length;
  document.getElementById("checklist-progress").textContent = `${checked} of ${boxes.length} steps completed`;
}

function updateWordCount() {
  const words = document
    .getElementById("statement-editor")
    .value.trim()
    .split(/\s+/)
    .filter(Boolean).length;
  document.getElementById("draft-word-count").textContent = `${words} words`;
}

function renderAssistant(data) {
  state.activeScholarshipId = data.scholarship_id;
  document.getElementById("assistant-scholarship-select").value = data.scholarship_id;
  document.getElementById("assistant-subtitle").textContent = `${data.scholarship_name} — ${data.demo_label}`;
  document.getElementById("assistant-mode-badge").textContent = formatModeLabel(data.ai_mode_used);

  const checklistEl = document.getElementById("checklist-items");
  checklistEl.innerHTML = "";
  data.checklist.forEach((step) => {
    const li = document.createElement("li");
    const label = document.createElement("label");
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.addEventListener("change", updateChecklistProgress);
    const span = document.createElement("span");
    span.textContent = step;
    label.appendChild(checkbox);
    label.appendChild(span);
    li.appendChild(label);
    checklistEl.appendChild(li);
  });
  updateChecklistProgress();

  const notesEl = document.getElementById("assistant-notes");
  notesEl.innerHTML = "";
  data.notes_for_student.forEach((note) => {
    const li = document.createElement("li");
    li.textContent = note;
    notesEl.appendChild(li);
  });

  let draft = data.personal_statement_draft;
  if (state.profile.full_name) {
    draft = draft.replace("[Your Full Name]", state.profile.full_name);
  }
  document.getElementById("statement-editor").value = draft;
  document.getElementById("draft-feedback").textContent = "";
  updateWordCount();

  document.getElementById("assistant-content").classList.remove("hidden");
}

async function openAssistantForScholarship(scholarshipId) {
  setActiveView("assistant");
  const targetId = scholarshipId || document.getElementById("assistant-scholarship-select").value;
  if (!targetId) return;

  document.getElementById("draft-feedback").textContent = "Generating checklist and draft...";
  try {
    const response = await fetch("/api/assistant", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        profile: toBackendProfilePayload(state.profile),
        scholarship_id: targetId,
      }),
    });
    if (!response.ok) throw new Error(`Request failed (${response.status})`);
    const data = await response.json();
    renderAssistant(data);
  } catch (err) {
    document.getElementById("assistant-subtitle").textContent = `Could not generate draft: ${err.message}`;
  }
}

/* Initialization & Events */
async function initApp() {
  populateProfileForm(state.profile);
  renderProfileSummary(state.profile);
  setProfileEditing(!hasSavedProfile(state.profile));

  try {
    const [healthRes, listRes] = await Promise.all([
      fetch("/api/health"),
      fetch("/api/scholarships"),
    ]);
    if (healthRes.ok) {
      const health = await healthRes.json();
      state.aiMode = health.ai_mode;
      document.getElementById("ai-mode-badge").textContent = formatModeLabel(health.ai_mode);
    } else {
      document.getElementById("ai-mode-badge").textContent = "Backend Offline";
    }
    if (listRes.ok) {
      const listData = await listRes.json();
      state.scholarshipsList = listData.scholarships || [];
      populateScholarshipPicker(state.scholarshipsList);
    }
  } catch {
    document.getElementById("ai-mode-badge").textContent = "Backend Offline";
  }

  await refreshMatches();
}

document.querySelectorAll("[data-view]").forEach((btn) => {
  btn.addEventListener("click", () => setActiveView(btn.dataset.view));
});

document.querySelectorAll("[data-go-view]").forEach((el) => {
  el.addEventListener("click", (event) => {
    event.preventDefault();
    setActiveView(el.dataset.goView);
  });
});

document.getElementById("mobile-menu-btn").addEventListener("click", () => {
  const nav = document.getElementById("main-nav");
  const isOpen = nav.classList.toggle("open");
  document.getElementById("mobile-menu-btn").setAttribute("aria-expanded", String(isOpen));
});

document.getElementById("edit-profile-btn").addEventListener("click", () => {
  setProfileEditing(true);
  document.getElementById("profile-save-status").textContent = "";
});

document.getElementById("cancel-edit-btn").addEventListener("click", () => {
  clearValidationErrors();
  populateProfileForm(state.profile);
  setProfileEditing(false);
});

document.getElementById("profile-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const validated = readAndValidateProfileForm();
  if (!validated) return;

  state.profile = validated;
  saveProfileToStorage(validated);
  renderProfileSummary(validated);
  setProfileEditing(false);
  document.getElementById("profile-save-status").textContent = "Profile saved in browser!";
  await refreshMatches();
});

document.getElementById("load-sample-btn").addEventListener("click", () => {
  const sample = {
    full_name: "Ayesha Khan",
    email: "ayesha.khan@example.edu.pk",
    education_level: "undergraduate",
    degree_program: "Computer Science",
    university: "University of the Punjab",
    cgpa: 3.55,
    marks_percentage: 84.0,
    city: "Lahore",
    scholarship_interests: ["stem", "merit"],
    has_need_context: true,
    career_goal: "Building Urdu and English AI study tools for Pakistani students.",
  };
  setProfileEditing(true);
  clearValidationErrors();
  populateProfileForm(sample);
  document.getElementById("profile-save-status").textContent = "Sample loaded—click Save Profile to persist.";
});

document.getElementById("clear-profile-btn").addEventListener("click", async () => {
  localStorage.removeItem(PROFILE_STORAGE_KEY);
  state.profile = defaultProfile();
  clearValidationErrors();
  populateProfileForm(state.profile);
  renderProfileSummary(state.profile);
  setProfileEditing(true);
  document.getElementById("profile-save-status").textContent = "Profile cleared.";
  await refreshMatches();
});

document.getElementById("finder-refresh-btn").addEventListener("click", refreshMatches);
document.getElementById("finder-type-filter").addEventListener("change", () => {
  if (state.latestMatchData) renderMatches(state.latestMatchData);
});
document.getElementById("finder-search-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    refreshMatches();
  }
});

document.getElementById("generate-assistant-btn").addEventListener("click", () => {
  openAssistantForScholarship(document.getElementById("assistant-scholarship-select").value);
});

document.getElementById("statement-editor").addEventListener("input", updateWordCount);

document.getElementById("copy-draft-btn").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(document.getElementById("statement-editor").value);
    document.getElementById("draft-feedback").textContent = "Copied to clipboard.";
  } catch {
    document.getElementById("draft-feedback").textContent = "Select and copy the text manually.";
  }
});

document.getElementById("download-draft-btn").addEventListener("click", () => {
  const editorVal = document.getElementById("statement-editor").value;
  const blob = new Blob([editorVal], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${state.activeScholarshipId || "personal"}-statement.txt`;
  link.click();
  URL.revokeObjectURL(url);
  document.getElementById("draft-feedback").textContent = "Downloaded .txt file.";
});

initApp();
