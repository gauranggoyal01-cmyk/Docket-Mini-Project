/* ==========================================================================
   Docket — shared front-end logic
   --------------------------------------------------------------------------
   Talks to the Flask backend over fetch(). The backend (backend/app.py)
   serves this file too, from the same address -- so just run `python
   run.py` in backend/ and open the page it opens for you. There's no
   separate frontend server and nothing to configure here.

   File is organised in three parts:
     1. SESSION + API LAYER   -- token storage and every fetch() call
     2. UI LAYER              -- page interactions (nav, tabs, forms, ...)
     3. Small formatting/helper functions used by both
   ========================================================================== */

/* Same-origin now -- the Flask backend serves this file too, so a plain
   relative path always reaches the right place, regardless of host/port. */
const API_BASE_URL = window.DOCKET_API_BASE_URL || "/api";

/* ------------------------- 1a. Session storage --------------------------- */
/* Storing the JWT in localStorage is the standard approach for a plain
   HTML/JS frontend talking to a token-based API. This file is meant to be
   downloaded and run locally / hosted, not previewed inside a sandboxed
   iframe, so that's the right tool here. */
const Session = {
  TOKEN_KEY: "docket_token",
  ROLE_KEY: "docket_role",
  USER_KEY: "docket_user",

  save(token, role, user) {
    localStorage.setItem(this.TOKEN_KEY, token);
    localStorage.setItem(this.ROLE_KEY, role);
    localStorage.setItem(this.USER_KEY, JSON.stringify(user || {}));
  },
  getToken() {
    return localStorage.getItem(this.TOKEN_KEY);
  },
  getRole() {
    return localStorage.getItem(this.ROLE_KEY);
  },
  getUser() {
    try {
      return JSON.parse(localStorage.getItem(this.USER_KEY) || "{}");
    } catch (e) {
      return {};
    }
  },
  clear() {
    localStorage.removeItem(this.TOKEN_KEY);
    localStorage.removeItem(this.ROLE_KEY);
    localStorage.removeItem(this.USER_KEY);
  },
  isLoggedIn() {
    return Boolean(this.getToken());
  },
};

/* ------------------------- 1b. API layer ---------------------------------- */
async function apiRequest(path, { method = "GET", body, auth = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth && Session.getToken()) {
    headers.Authorization = "Bearer " + Session.getToken();
  }

  let response;
  try {
    response = await fetch(API_BASE_URL + path, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (networkError) {
    throw new Error("Could not reach the Docket API. Is the backend running?");
  }

  const payload = await response.json().catch(() => ({}));

  // On a logged-in request, a 401 means the login itself is no longer valid
  // (it expired, or the server's secret key changed) -- not something the
  // person can fix on this page. Forget it and go back to the login page.
  // Wrong-password errors never reach this: login/register use auth:false.
  if (auth && response.status === 401) {
    Session.clear();
    window.location.href = "login.html?expired=1";
    throw new Error(payload.message || "Your session has expired. Please log in again.");
  }
  if (!response.ok || payload.success === false) {
    throw new Error(payload.message || "Something went wrong");
  }
  return payload.data;
}

const DocketAPI = {
  login(role, email, password) {
    return apiRequest(`/auth/login/${role}`, {
      method: "POST",
      body: { email, password },
      auth: false,
    });
  },
  register(role, formData) {
    return apiRequest(`/auth/register/${role}`, {
      method: "POST",
      body: formData,
      auth: false,
    });
  },
  listInterviewers() {
    return apiRequest("/interviewers", { auth: false });
  },
  getUpcomingInterviews() {
    return apiRequest("/interviews");
  },
  getInterviewById(id) {
    return apiRequest(`/interviews/${id}`);
  },
  scheduleInterview(details) {
    return apiRequest("/interviews", { method: "POST", body: details });
  },
  updateInterviewStatus(id, status) {
    return apiRequest(`/interviews/${id}/status`, {
      method: "PATCH",
      body: { status },
    });
  },
  submitFeedback(interviewId, data) {
    return apiRequest(`/feedback/${interviewId}`, { method: "POST", body: data });
  },
  getProfile() {
    return apiRequest("/profile");
  },
  updateProfile(data) {
    return apiRequest("/profile", { method: "PUT", body: data });
  },
  changePassword(currentPassword, newPassword) {
    return apiRequest("/auth/password", {
      method: "PUT",
      body: { currentPassword, newPassword },
    });
  },
};

/* ------------------------------ 2. UI LAYER ------------------------------ */

document.addEventListener("DOMContentLoaded", () => {
  guardProtectedPage();
  initMobileNav();
  initSidebarToggle();
  initRoleTabs();
  initPasswordToggles();
  initAuthForms();
  initSessionNotice();
  applyRoleBasedDisplay();
  applyCurrentUser();
  initLogoutLinks();
  initScheduleForm();
  loadInterviewerOptions();
  initDashboardTables();
  initAvailabilityGrid();
  initFaqAccordion();
  initProfileTabs();
  initAvatarUpload();
  initInterviewDetailsPage();
  initStarRating();
  initFeedbackForm();
  initContactForm();
  initToastFromQueryString();
  initProfilePage();
});

/* Redirect signed-out visitors away from any dashboard-style page.
   `.app-shell` only wraps the protected pages, never the public/marketing
   ones, so its presence is a reliable signal without a per-page flag. */
function guardProtectedPage() {
  const isProtectedPage = document.querySelector(".app-shell") !== null;
  if (isProtectedPage && !Session.isLoggedIn()) {
    window.location.href = "login.html";
  }
}

/* Mobile nav (marketing pages) */
function initMobileNav() {
  const toggle = document.querySelector(".nav-toggle");
  const links = document.querySelector(".nav-links");
  if (!toggle || !links) return;
  toggle.addEventListener("click", () => {
    const open = links.classList.toggle("is-open-mobile");
    links.style.cssText = open
      ? "display:flex;position:absolute;top:76px;left:0;right:0;background:var(--paper);flex-direction:column;padding:20px 24px;border-bottom:1px solid var(--line);gap:18px;"
      : "";
  });
}

/* Sidebar toggle (dashboard pages, mobile) */
function initSidebarToggle() {
  const toggle = document.querySelector(".sidebar-toggle");
  const sidebar = document.querySelector(".sidebar");
  if (!toggle || !sidebar) return;
  toggle.addEventListener("click", () => sidebar.classList.toggle("is-open"));
  document.addEventListener("click", (e) => {
    if (
      sidebar.classList.contains("is-open") &&
      !sidebar.contains(e.target) &&
      e.target !== toggle &&
      !toggle.contains(e.target)
    ) {
      sidebar.classList.remove("is-open");
    }
  });
}

/* Role tabs shared by login.html / register.html */
/* Role tabs shared by login.html / register.html */
function initRoleTabs() {
  const tabBar = document.querySelector(".role-tabs");
  if (!tabBar) return;
  const tabs = tabBar.querySelectorAll(".role-tab");
  const fieldGroups = document.querySelectorAll(".role-fields");
  const submitLabel = document.querySelector("[data-role-submit-label]");

  // FIX: Ensure the correct role is attached to the form on initial page load
  const activeTab = document.querySelector(".role-tab.is-active") || tabs[0];
  const pageForm = document.querySelector("form");
  if (pageForm && activeTab) {
    pageForm.dataset.activeRole = activeTab.dataset.role;
  }

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const role = tab.dataset.role;
      tabs.forEach((t) => t.classList.toggle("is-active", t === tab));
      fieldGroups.forEach((fg) =>
        fg.classList.toggle("is-active", fg.dataset.roleFields === role)
      );
      if (submitLabel) {
        submitLabel.textContent =
          submitLabel.dataset.roleSubmitLabel === "login"
            ? role === "company"
              ? "Log in as company"
              : "Log in as interviewer"
            : role === "company"
            ? "Create company account"
            : "Create interviewer account";
      }
      
      // FIX: Find the form globally if the tabs are outside the form wrapper
      const targetForm = tabBar.closest("form") || document.querySelector("form");
      if (targetForm) targetForm.dataset.activeRole = role;
    });
  });
}

/* Show/hide password fields (no matching button in the current pages yet,
   kept here so adding one later -- <button class="password-toggle"> next
   to any password input -- works with no further JS changes). */
function initPasswordToggles() {
  document.querySelectorAll(".password-toggle").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = btn.parentElement.querySelector("input");
      if (!input) return;
      input.type = input.type === "password" ? "text" : "password";
    });
  });
}

/* Generic validation helper */
function validateForm(form) {
  let valid = true;
  form
    .querySelectorAll(
      ".role-fields.is-active [required], .form-group:not(.role-fields) [required], form > .form-group [required]"
    )
    .forEach((input) => {
      if (
        input.closest(".role-fields") &&
        !input.closest(".role-fields").classList.contains("is-active")
      ) {
        return;
      }
      const group = input.closest(".form-group");
      const errorEl = group ? group.querySelector(".form-error") : null;
      let fieldValid = input.value.trim() !== "";
      if (fieldValid && input.type === "email") {
        fieldValid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(input.value);
      }
      input.classList.toggle("is-invalid", !fieldValid);
      if (errorEl) errorEl.classList.toggle("is-visible", !fieldValid);
      if (!fieldValid) valid = false;
    });

  const pw = form.querySelector('input[data-role="password"]');
  const confirmPw = form.querySelector('input[data-role="password-confirm"]');
  if (pw && confirmPw) {
    const match = pw.value === confirmPw.value && confirmPw.value !== "";
    confirmPw.classList.toggle("is-invalid", !match);
    const err = confirmPw.closest(".form-group").querySelector(".form-error");
    if (err) err.classList.toggle("is-visible", !match);
    if (!match) valid = false;
  }
  return valid;
}

/* Login / register: real calls to the Flask backend */
function initAuthForms() {
  const loginForm = document.querySelector("#loginForm");
  const registerForm = document.querySelector("#registerForm");

  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!validateForm(loginForm)) return;
      const role = loginForm.dataset.activeRole || "company";
      const btn = loginForm.querySelector('[type="submit"]');
      const email = loginForm.querySelector("#loginEmail").value.trim();
      const password = loginForm.querySelector("#loginPassword").value;

      hideFormError(loginForm);
      setLoading(btn, true);
      try {
        const result = await DocketAPI.login(role, email, password);
        Session.save(result.token, result.role, result.user);
        window.location.href =
          result.role === "interviewer"
            ? "interviewer-dashboard.html"
            : "company-dashboard.html";
      } catch (err) {
        setLoading(btn, false);
        showFormError(loginForm, err.message);
      }
    });
  }

  if (registerForm) {
    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!validateForm(registerForm)) return;
      const role = registerForm.dataset.activeRole || "company";
      const btn = registerForm.querySelector('[type="submit"]');

      hideFormError(registerForm);
      setLoading(btn, true);
      try {
        const payload = collectRegisterPayload(registerForm, role);
        const result = await DocketAPI.register(role, payload);
        Session.save(result.token, result.role, result.user);
        window.location.href =
          (result.role === "interviewer"
            ? "interviewer-dashboard.html"
            : "company-dashboard.html") + "?welcome=1";
      } catch (err) {
        setLoading(btn, false);
        showFormError(registerForm, err.message);
      }
    });
  }
}

function collectRegisterPayload(form, role) {
  const email = form.querySelector("#regEmail").value.trim();
  const password = form.querySelector("#regPassword").value;

  if (role === "company") {
    return {
      name: form.querySelector("#companyName").value.trim(),
      contactName: form.querySelector("#contactName").value.trim(),
      companySize: form.querySelector("#companySize").value,
      industry: form.querySelector("#industry").value,
      email,
      password,
    };
  }
  return {
    fullName: form.querySelector("#fullName").value.trim(),
    expertise: form.querySelector("#expertise").value,
    experience: Number(form.querySelector("#experience").value) || 0,
    email,
    password,
  };
}

function showFormError(form, message) {
  const banner = form.querySelector(".form-banner-error");
  if (!banner) return;
  banner.textContent = message;
  banner.classList.add("is-visible");
}
function hideFormError(form) {
  const banner = form.querySelector(".form-banner-error");
  if (banner) banner.classList.remove("is-visible");
}

function setLoading(btn, isLoading) {
  if (!btn) return;
  btn.classList.toggle("is-loading", isLoading);
  btn.disabled = isLoading;
}

/* Schedule-interview form: real POST /api/interviews */
function initScheduleForm() {
  const form = document.querySelector("#scheduleForm");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateForm(form)) return;
    const btn = form.querySelector('[type="submit"]');
    hideFormError(form);
    setLoading(btn, true);

    const payload = {
      candidateName: form.querySelector("#candidate").value.trim(),
      position: form.querySelector("#position").value.trim(),
      interviewerId: form.querySelector("#interviewer").value,
      type: form.querySelector("#type").value,
      duration: parseInt(form.querySelector("#duration").value, 10) || 45,
      date: form.querySelector("#date").value,
      time: form.querySelector("#time").value,
      mode: form.querySelector("#mode").value,
      notes: form.querySelector("#notes").value,
    };

    try {
      await DocketAPI.scheduleInterview(payload);
      window.location.href = "company-dashboard.html?scheduled=1";
    } catch (err) {
      setLoading(btn, false);
      showFormError(form, err.message);
    }
  });

  // Live summary panel
  const summary = document.querySelector("#scheduleSummary");
  if (summary) {
    form.addEventListener("input", () => {
      const get = (name) => {
        const el = form.querySelector(`[name="${name}"]`);
        return el && el.value ? el.value : null;
      };
      const interviewerSelect = form.querySelector('[name="interviewer"]');
      const interviewerLabel =
        interviewerSelect && interviewerSelect.selectedIndex > 0
          ? interviewerSelect.options[interviewerSelect.selectedIndex].text
          : null;

      const rows = {
        Candidate: get("candidate"),
        Position: get("position"),
        Interviewer: interviewerLabel,
        Type: get("type"),
        Date: get("date"),
        Time: get("time"),
      };
      summary.innerHTML = Object.entries(rows)
        .map(
          ([label, val]) => `
        <div style="display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid var(--line);font-size:0.88rem;">
          <span style="color:var(--text-muted);">${label}</span>
          <strong style="color:var(--ink);">${val || "—"}</strong>
        </div>
      `
        )
        .join("");
    });
  }
}

/* Populate the interviewer <select> on the schedule form from the real API */
async function loadInterviewerOptions() {
  const select = document.querySelector("#interviewer");
  if (!select) return;
  try {
    const interviewers = await DocketAPI.listInterviewers();
    select.innerHTML =
      '<option value="">Select an available interviewer</option>' +
      interviewers
        .map(
          (iv) =>
            `<option value="${iv.id}">${iv.name} — ${iv.expertise || "General"}</option>`
        )
        .join("");
  } catch (err) {
    select.innerHTML = `<option value="">Could not load interviewers</option>`;
  }
}

/* Render the real interview list on both dashboards, plus the interviewer
   roster table on the company dashboard. */
function initDashboardTables() {
  document.querySelectorAll("[data-render-interviews]").forEach(async (tbody) => {
    const role = tbody.dataset.renderInterviews;
    try {
      const rows = await DocketAPI.getUpcomingInterviews();
      const statCount = document.querySelector("#statUpcomingCount");
      if (statCount) {
        statCount.textContent = rows.filter(
          (r) => r.status !== "cancelled" && r.status !== "completed"
        ).length;
      }
      tbody.innerHTML = rows.length
        ? rows.map((row) => renderInterviewRow(row, role)).join("")
        : `<tr><td colspan="5"><div class="empty-state"><h3>No interviews yet</h3><p>Nothing on the calendar right now.</p></div></td></tr>`;
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="5" style="padding:24px;text-align:center;color:var(--text-muted);">${err.message}</td></tr>`;
    }
  });

  document.querySelectorAll("[data-render-interviewer-roster]").forEach(async (tbody) => {
    try {
      const rows = await DocketAPI.listInterviewers();
      tbody.innerHTML = rows
        .map(
          (iv) => `
        <tr>
          <td><div class="cell-primary"><div class="avatar avatar-sm">${initials(iv.name)}</div><div class="who"><strong>${iv.name}</strong></div></div></td>
          <td>${iv.expertise || "—"}</td>
          <td><span class="badge badge-confirmed">On roster</span></td>
        </tr>
      `
        )
        .join("");
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="3" style="padding:24px;text-align:center;color:var(--text-muted);">${err.message}</td></tr>`;
    }
  });
}

function renderInterviewRow(row, role) {
  const badgeClass = statusBadgeClass(row.status);
  const otherParty = role === "interviewer" ? row.company : row.interviewer;
  return `
    <tr>
      <td>
        <div class="cell-primary">
          <div class="avatar avatar-sm">${initials(row.candidate)}</div>
          <div class="who">
            <strong>${row.candidate}</strong>
            <span>${row.position}</span>
          </div>
        </div>
      </td>
      <td>${otherParty || "—"}</td>
      <td class="cell-time"><strong>${formatDateOnly(row.date)}</strong><span>${formatTimeOnly(row.time)} · ${row.duration} min</span></td>
      <td><span class="badge ${badgeClass}">${capitalize(row.status)}</span></td>
      <td>
        <div class="row-actions">
          <a class="btn btn-outline btn-sm" href="interview-details.html?id=${row.id}&role=${role}">View</a>
        </div>
      </td>
    </tr>
  `;
}

/* Availability grid (interviewer dashboard) -- visual toggle only.
   controllers.py already has set_availability_slot() ready to persist
   this; it just isn't wired to a route yet (see the "Adding a new
   endpoint" note at the bottom of backend/routes.py). */
function initAvailabilityGrid() {
  document.querySelectorAll(".avail-cell:not(.is-booked)").forEach((cell) => {
    cell.addEventListener("click", () => cell.classList.toggle("is-available"));
  });
}

/* FAQ accordion (about page) */
function initFaqAccordion() {
  document.querySelectorAll(".faq-item").forEach((item) => {
    const question = item.querySelector(".faq-question");
    const answer = item.querySelector(".faq-answer");
    if (!question || !answer) return;
    question.addEventListener("click", () => {
      const isOpen = item.classList.contains("is-open");
      document.querySelectorAll(".faq-item.is-open").forEach((other) => {
        if (other !== item) {
          other.classList.remove("is-open");
          other.querySelector(".faq-answer").style.maxHeight = null;
        }
      });
      item.classList.toggle("is-open", !isOpen);
      answer.style.maxHeight = !isOpen ? answer.scrollHeight + "px" : null;
    });
  });
}

/* Profile page tabs */
function initProfileTabs() {
  const bar = document.querySelector(".tab-bar");
  if (!bar) return;
  const tabs = bar.querySelectorAll(".tab-btn");
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.toggle("is-active", t === tab));
      document
        .querySelectorAll(".tab-panel")
        .forEach((p) => p.classList.toggle("is-active", p.dataset.tab === tab.dataset.tab));
    });
  });
}

/* Avatar upload preview via FileReader -- fully client-side, no storage needed */
function initAvatarUpload() {
  const input = document.querySelector("#avatarInput");
  const preview = document.querySelector("#avatarPreview");
  const trigger = document.querySelector("#avatarTrigger");
  if (!input || !preview) return;
  if (trigger) trigger.addEventListener("click", () => input.click());
  input.addEventListener("change", () => {
    const file = input.files && input.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      preview.innerHTML = `<img src="${e.target.result}" alt="Profile photo preview">`;
    };
    reader.readAsDataURL(file);
  });
}

/* Which role governs a shared page's display: the logged-in session takes
   priority; a ?role= URL param is only a fallback for viewing the page
   without being logged in. */
function getEffectiveRole() {
  return Session.getRole() || new URLSearchParams(window.location.search).get("role");
}

function applyRoleBasedDisplay() {
  const role = getEffectiveRole();
  if (!role) return;

  document.querySelectorAll("[data-role-show]").forEach((el) => {
    el.style.display = el.dataset.roleShow === role ? "" : "none";
  });
  document.querySelectorAll("[data-role-href]").forEach((el) => {
    el.setAttribute("href", el.dataset.roleHref.split("|")[role === "interviewer" ? 1 : 0]);
  });
  document.querySelectorAll("[data-role-text]").forEach((el) => {
    const value = el.dataset.roleText.split("|")[role === "interviewer" ? 1 : 0];
    if (el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
      el.value = value;
    } else {
      el.textContent = value;
    }
  });
}

/* Fill in the logged-in user's real name/initials wherever a page asks for it */
function applyCurrentUser() {
  if (!Session.isLoggedIn()) return;
  const user = Session.getUser();
  const role = Session.getRole();
  const roleLabel = role === "company" ? "Company account" : "Interviewer account";
  const firstName = (user.name || "").split(" ")[0];

  document.querySelectorAll('[data-current-user="name"]').forEach((el) => {
    el.textContent = user.name || "";
  });
  document.querySelectorAll('[data-current-user="initials"]').forEach((el) => {
    if (el.querySelector("img")) return; // keep an uploaded photo preview
    el.textContent = initials(user.name || "");
  });
  document.querySelectorAll('[data-current-user="role-label"]').forEach((el) => {
    el.textContent = roleLabel;
  });
  document.querySelectorAll('[data-current-user="welcome"]').forEach((el) => {
    el.textContent = `Welcome back, ${firstName || "there"}`;
  });
}

function initLogoutLinks() {
  document.querySelectorAll(".logout-link").forEach((link) => {
    link.addEventListener("click", () => Session.clear());
  });
}

/* interview-details.html: fetch the real record by ?id= and populate it */
function initInterviewDetailsPage() {
  const nameEl = document.querySelector("#detailName");
  if (!nameEl) return; // not on this page

  const interviewId = new URLSearchParams(window.location.search).get("id");
  if (!interviewId) {
    nameEl.textContent = "No interview selected";
    return;
  }

  DocketAPI.getInterviewById(interviewId)
    .then((data) => {
      setText("#detailAvatar", initials(data.candidate || ""));
      nameEl.textContent = data.candidate || "Unknown candidate";
      setText("#detailSubtitle", `${data.position || ""} · Interview #${data.id}`);

      const badge = document.querySelector("#detailStatusBadge");
      if (badge) {
        badge.textContent = capitalize(data.status);
        badge.className = "badge " + statusBadgeClass(data.status);
        badge.style.fontSize = "0.85rem";
        badge.style.padding = "7px 14px";
      }

      setText("#detailDateTime", formatDateTime(data.date, data.time));
      setText("#detailDuration", `${data.duration || "—"} minutes`);
      setText("#detailInterviewerName", data.interviewer || "—");
      setText("#detailCompanyName", data.company || "—");
      setText("#detailType", data.type || "—");
      setText("#detailMode", data.mode || "—");
      setText("#detailNotes", data.notes || "No notes were added.");
      setText("#detailCandidateEmail", "Not collected in this demo");
      setText("#detailCandidateExperience", "Not collected in this demo");

      const feedbackItem = document.querySelector("#activityFeedbackItem");
      if (feedbackItem) {
        feedbackItem.classList.toggle("is-pending", !data.hasFeedback);
        setText(
          "#activityFeedbackTime",
          data.hasFeedback ? "Submitted" : "Pending — after the interview"
        );
      }

      const feedbackForm = document.querySelector("#feedbackForm");
      if (feedbackForm) feedbackForm.dataset.interviewId = data.id;

      const cancelBtn = document.querySelector("#cancelInterviewBtn");
      if (cancelBtn) {
        cancelBtn.addEventListener("click", () => cancelInterview(data.id, cancelBtn));
      }
    })
    .catch((err) => {
      nameEl.textContent = "Could not load this interview";
      setText("#detailSubtitle", err.message);
    });
}

async function cancelInterview(interviewId, btn) {
  if (!window.confirm("Cancel this interview? This cannot be undone.")) return;
  setLoading(btn, true);
  try {
    await DocketAPI.updateInterviewStatus(interviewId, "cancelled");
    window.location.reload();
  } catch (err) {
    setLoading(btn, false);
    showToast(err.message);
  }
}

/* Star rating widget (feedback form) */
function initStarRating() {
  document.querySelectorAll(".star-rating").forEach((group) => {
    const btns = [...group.querySelectorAll(".star-btn")];
    const hidden = group.parentElement.querySelector('input[type="hidden"]');
    btns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const val = Number(btn.dataset.value);
        btns.forEach((b) => b.classList.toggle("is-filled", Number(b.dataset.value) <= val));
        if (hidden) hidden.value = val;
      });
    });
  });
}

/* Feedback form: real POST /api/feedback/<interviewId> */
function initFeedbackForm() {
  const form = document.querySelector("#feedbackForm");
  if (!form) return;
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = form.querySelector('[type="submit"]');
    const interviewId =
      form.dataset.interviewId || new URLSearchParams(window.location.search).get("id");
    if (!interviewId) {
      showToast("Could not determine which interview this feedback is for.");
      return;
    }

    const payload = {
      rating: Number(form.querySelector('input[name="rating"]').value) || null,
      strengths: form.querySelector("#strengths").value,
      improvements: form.querySelector("#improvement").value,
      recommendation: form.querySelector("#recommendation").value,
    };

    setLoading(btn, true);
    try {
      await DocketAPI.submitFeedback(interviewId, payload);
      setLoading(btn, false);
      btn.textContent = "Feedback submitted";
      showToast("Feedback saved to the interview record.");
    } catch (err) {
      setLoading(btn, false);
      showToast(err.message);
    }
  });
}

/* Contact form (about.html) -- no backend endpoint for this yet, so it
   stays a friendly local simulation rather than a real submission. */
function initContactForm() {
  const form = document.querySelector("#contactForm");
  if (!form) return;
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    if (!validateForm(form)) return;
    const btn = form.querySelector('[type="submit"]');
    setLoading(btn, true);
    setTimeout(() => {
      setLoading(btn, false);
      form.reset();
      showToast("Message sent — we'll get back to you soon.");
    }, 700);
  });
}

function showToast(message) {
  const toast = document.querySelector("#toast");
  if (!toast) return;
  toast.querySelector("span").textContent = message;
  toast.classList.add("is-visible");
  setTimeout(() => toast.classList.remove("is-visible"), 3600);
}

/* Show a success toast when redirected with ?scheduled=1 or ?welcome=1 */
function initToastFromQueryString() {
  const params = new URLSearchParams(window.location.search);
  if (params.get("scheduled")) showToast("Interview scheduled and invites sent.");
  else if (params.get("welcome")) showToast("Account created. Welcome to Docket.");
}

/* login.html?expired=1 -- where apiRequest sends you when a login stops working */
function initSessionNotice() {
  const form = document.querySelector("#loginForm");
  if (form && new URLSearchParams(window.location.search).get("expired")) {
    showFormError(form, "Your session has expired. Please log in again.");
  }
}

/* Profile page: fill every field from the real account, then wire up the two
   buttons. The login token says whether this is a company or an interviewer,
   so the same page and the same three API calls serve both. */
async function initProfilePage() {
  const saveBtn = document.querySelector("#saveProfileBtn");
  const passwordBtn = document.querySelector("#updatePasswordBtn");
  if (!saveBtn || !passwordBtn) return; // not the profile page

  const role = Session.getRole();
  const infoPanel = saveBtn.closest(".panel-body");
  const passwordPanel = passwordBtn.closest(".panel-body");

  // 1. Load the real record (fresher than what login stored) and fill the form.
  try {
    const user = await DocketAPI.getProfile();
    Session.save(Session.getToken(), role, user);
    applyCurrentUser(); // sidebar name + avatar letters
    fillProfileForm(role, user);
  } catch (err) {
    showFormError(infoPanel, err.message);
  }

  // 2. Save changes -> PUT /api/profile
  saveBtn.addEventListener("click", async () => {
    hideFormError(infoPanel);
    const payload =
      role === "company"
        ? {
            name: fieldValue("#pName"),
            contactName: fieldValue("#pContact"),
            industry: fieldValue("#pIndustry"),
            companySize: fieldValue("#pCompanySize"),
          }
        : {
            fullName: fieldValue("#pNameI"),
            expertise: fieldValue("#pExpertise"),
            experience: fieldValue("#pExperience") || "0",
          };

    setLoading(saveBtn, true);
    try {
      const updated = await DocketAPI.updateProfile(payload);
      Session.save(Session.getToken(), role, updated);
      applyCurrentUser(); // the new name shows up in the sidebar straight away
      showToast("Profile saved.");
    } catch (err) {
      showFormError(infoPanel, err.message);
    } finally {
      setLoading(saveBtn, false);
    }
  });

  // 3. Update password -> PUT /api/auth/password
  passwordBtn.addEventListener("click", async () => {
    hideFormError(passwordPanel);
    const current = document.querySelector("#curPass").value;
    const next = document.querySelector("#newPass").value;
    const confirm = document.querySelector("#confPass").value;

    if (!current || !next || !confirm) {
      return showFormError(passwordPanel, "Fill in all three password fields.");
    }
    if (next.length < 6) {
      return showFormError(passwordPanel, "New password must be at least 6 characters.");
    }
    if (next !== confirm) {
      return showFormError(passwordPanel, "New password and confirmation don't match.");
    }

    setLoading(passwordBtn, true);
    try {
      await DocketAPI.changePassword(current, next);
      ["#curPass", "#newPass", "#confPass"].forEach((s) => {
        document.querySelector(s).value = "";
      });
      showToast("Password updated.");
    } catch (err) {
      showFormError(passwordPanel, err.message);
    } finally {
      setLoading(passwordBtn, false);
    }
  });
}

function fillProfileForm(role, user) {
  setValue("#pEmail", user.email);
  if (role === "company") {
    setValue("#pName", user.name);
    setValue("#pContact", user.contactName);
    setSelectValue("#pIndustry", user.industry);
    setSelectValue("#pCompanySize", user.companySize);
  } else {
    setValue("#pNameI", user.name);
    setSelectValue("#pExpertise", user.expertise);
    setValue("#pExperience", user.yearsExperience);
  }
}

function fieldValue(selector) {
  const el = document.querySelector(selector);
  return el ? el.value.trim() : "";
}

function setValue(selector, value) {
  const el = document.querySelector(selector);
  if (el) el.value = value === null || value === undefined ? "" : value;
}

/* Select the account's real value, even if the dropdown doesn't list it (the
   demo data has "Backend Development (Java)", for instance), and show "Not
   set" rather than a misleading first option when there's no value at all. */
function setSelectValue(selector, value) {
  const select = document.querySelector(selector);
  if (!select) return;
  const has = (v) => [...select.options].some((o) => o.value === v);
  if (!value) {
    if (!has("")) select.insertBefore(new Option("Not set", ""), select.firstChild);
    select.value = "";
    return;
  }
  if (!has(value)) select.add(new Option(value, value));
  select.value = value;
}

/* ------------------------------ 3. Helpers -------------------------------- */
function capitalize(s) {
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : "";
}

function initials(name) {
  return (name || "")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0].toUpperCase())
    .join("");
}

function statusBadgeClass(status) {
  if (status === "confirmed") return "badge-confirmed";
  if (status === "pending") return "badge-pending";
  if (status === "cancelled") return "badge-cancelled";
  return "badge-completed";
}

function formatDateOnly(dateStr) {
  if (!dateStr) return "—";
  const [year, month, day] = dateStr.split("-");
  return new Date(year, month - 1, day).toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
  });
}

function formatTimeOnly(timeStr) {
  if (!timeStr) return "—";
  const [hour, minute] = timeStr.split(":").map(Number);
  const period = hour >= 12 ? "PM" : "AM";
  const hour12 = hour % 12 === 0 ? 12 : hour % 12;
  return `${hour12}:${String(minute).padStart(2, "0")} ${period}`;
}

function formatDateTime(dateStr, timeStr) {
  if (!dateStr || !timeStr) return "—";
  return `${formatDateOnly(dateStr)}, ${formatTimeOnly(timeStr)}`;
}

function setText(selector, value) {
  const el = document.querySelector(selector);
  if (el) el.textContent = value;
}
