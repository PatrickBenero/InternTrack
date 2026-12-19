(function () {
  "use strict";

  function getCsrfToken() {
    const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    if (match) return decodeURIComponent(match[1]);
    const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : "";
  }

  function showToast(message, variant) {
    let region = document.getElementById("it-toast-region");
    if (!region) {
      region = document.createElement("div");
      region.id = "it-toast-region";
      region.className = "it-toast-region";
      region.setAttribute("aria-live", "polite");
      document.body.appendChild(region);
    }
    const toast = document.createElement("div");
    toast.className = "it-toast" + (variant ? " it-toast-" + variant : "");
    toast.textContent = message;
    region.appendChild(toast);
    window.setTimeout(function () {
      toast.remove();
    }, 3200);
  }

  async function apiRequest(url, options) {
    const opts = Object.assign({ credentials: "same-origin" }, options || {});
    const headers = Object.assign({ Accept: "application/json" }, opts.headers || {});
    if (opts.body && !(opts.body instanceof FormData) && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    if (opts.method && opts.method.toUpperCase() !== "GET" && opts.method.toUpperCase() !== "HEAD") {
      headers["X-CSRFToken"] = getCsrfToken();
    }
    opts.headers = headers;

    const response = await fetch(url, opts);
    let data = null;
    const text = await response.text();
    if (text) {
      try {
        data = JSON.parse(text);
      } catch (_err) {
        data = { detail: text };
      }
    }
    if (!response.ok) {
      const errorMessage = extractApiError(data, response.status);
      const err = new Error(errorMessage);
      err.status = response.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  function extractApiError(data, status) {
    if (!data) return "Request failed (status " + status + ").";
    if (typeof data.detail === "string") return data.detail;
    if (typeof data === "object") {
      const parts = [];
      Object.keys(data).forEach(function (key) {
        const val = data[key];
        if (Array.isArray(val)) parts.push(key + ": " + val.join(" "));
        else if (typeof val === "string") parts.push(key + ": " + val);
      });
      if (parts.length) return parts.join(" | ");
    }
    return "Request failed (status " + status + ").";
  }

  /* 1. Password visibility toggles */
  function initPasswordToggles() {
    document.querySelectorAll('input[type="password"]').forEach(function (input) {
      if (input.dataset.toggleReady === "1") return;
      input.dataset.toggleReady = "1";
      const wrap = document.createElement("div");
      wrap.className = "it-password-wrap";
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "it-password-toggle";
      btn.textContent = "Show";
      btn.setAttribute("aria-label", "Show password");
      btn.addEventListener("click", function () {
        const visible = input.type === "text";
        input.type = visible ? "password" : "text";
        btn.textContent = visible ? "Show" : "Hide";
        btn.setAttribute("aria-label", visible ? "Show password" : "Hide password");
      });
      wrap.appendChild(btn);
    });
  }

  /* 2. Password strength indicator */
  function evaluatePassword(pw) {
    let score = 0;
    const checks = {
      length: pw.length >= 8,
      upper: /[A-Z]/.test(pw),
      lower: /[a-z]/.test(pw),
      digit: /\d/.test(pw),
      special: /[^A-Za-z0-9]/.test(pw),
    };
    if (checks.length) score += 1;
    if (checks.upper) score += 1;
    if (checks.lower) score += 1;
    if (checks.digit) score += 1;
    if (checks.special && pw.length >= 10) score += 1;
    return { score: score, checks: checks };
  }

  function initPasswordStrength() {
    const targets = document.querySelectorAll(
      'input[name="password1"], input[name="new_password1"], input[data-strength="true"]'
    );
    targets.forEach(function (input) {
      const container = input.closest(".mb-3") || input.parentNode.parentNode;
      if (!container || container.querySelector(".it-strength-meter")) return;
      const meter = document.createElement("div");
      meter.className = "it-strength-meter";
      const bar = document.createElement("div");
      bar.className = "it-strength-bar";
      meter.appendChild(bar);

      const label = document.createElement("div");
      label.className = "small text-muted mt-1";
      label.setAttribute("aria-live", "polite");

      const wrap = input.closest(".it-password-wrap") || input;
      wrap.insertAdjacentElement("afterend", meter);
      meter.insertAdjacentElement("afterend", label);

      function update() {
        const val = input.value || "";
        if (!val) {
          bar.style.width = "0%";
          bar.className = "it-strength-bar";
          label.textContent = "Use 8+ characters with uppercase, lowercase, and a number.";
          return;
        }
        const result = evaluatePassword(val);
        let pct = 25;
        let cls = "it-strength-weak";
        let text = "Weak";
        if (result.score >= 5) {
          pct = 100;
          cls = "it-strength-strong";
          text = "Strong";
        } else if (result.score === 4) {
          pct = 75;
          cls = "it-strength-good";
          text = "Good";
        } else if (result.score === 3) {
          pct = 50;
          cls = "it-strength-fair";
          text = "Fair";
        }
        bar.style.width = pct + "%";
        bar.className = "it-strength-bar " + cls;
        const missing = [];
        if (!result.checks.length) missing.push("8+ chars");
        if (!result.checks.upper) missing.push("uppercase");
        if (!result.checks.lower) missing.push("lowercase");
        if (!result.checks.digit) missing.push("number");
        label.textContent = missing.length
          ? "Strength: " + text + " — add " + missing.join(", ")
          : "Strength: " + text + " — meets all requirements";
      }

      input.addEventListener("input", update);
      update();
    });
  }

  /* 3. Conditional form fields driven by show_when="field:value" */
  function initConditionalFields() {
    document.querySelectorAll("[show_when]").forEach(function (field) {
      const rule = field.getAttribute("show_when");
      if (!rule || rule.indexOf(":") === -1) return;
      const parts = rule.split(":");
      const targetName = parts[0].trim();
      const expectedValue = parts.slice(1).join(":").trim();
      const form = field.closest("form");
      if (!form) return;
      const controller = form.querySelector('[name="' + targetName + '"]');
      if (!controller) return;
      const wrapper = field.closest(".mb-3") || field.parentNode;

      function sync() {
        const active = controller.value === expectedValue;
        wrapper.classList.toggle("it-field-hidden", !active);
        field.required = active;
      }

      controller.addEventListener("change", sync);
      sync();
    });
  }

  /* 4. Client-side validation helpers */
  function setFieldFeedback(field, message) {
    const wrapper = field.closest(".mb-3") || field.parentNode;
    let feedback = wrapper.querySelector(".it-js-feedback");
    if (!message) {
      field.classList.remove("is-invalid");
      if (feedback) feedback.remove();
      return;
    }
    field.classList.add("is-invalid");
    if (!feedback) {
      feedback = document.createElement("div");
      feedback.className = "invalid-feedback d-block it-js-feedback";
      wrapper.appendChild(feedback);
    }
    feedback.textContent = message;
  }

  function initClientValidation() {
    const emailRe = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    const phoneRe = /^\+?[0-9][0-9\-\s]{7,18}$/;

    document.querySelectorAll("form[data-validate='true']").forEach(function (form) {
      function validateField(field) {
        if (field.closest(".it-field-hidden")) {
          setFieldFeedback(field, "");
          return true;
        }
        const value = (field.value || "").trim();
        const name = field.getAttribute("name") || "";

        if (field.required && !value) {
          setFieldFeedback(field, "This field is required.");
          return false;
        }
        if (value && field.type === "email" && !emailRe.test(value)) {
          setFieldFeedback(field, "Enter a valid email address.");
          return false;
        }
        if (value && name === "phone" && !phoneRe.test(value)) {
          setFieldFeedback(field, "Enter a valid phone number, e.g. +91 9876543210.");
          return false;
        }
        if (name === "password1" && value) {
          const check = evaluatePassword(value).checks;
          if (!check.length || !check.upper || !check.lower || !check.digit) {
            setFieldFeedback(field, "Use 8+ chars with uppercase, lowercase, and a number.");
            return false;
          }
        }
        if (name === "password2") {
          const p1 = form.querySelector('[name="password1"]');
          if (p1 && value !== p1.value) {
            setFieldFeedback(field, "Passwords do not match.");
            return false;
          }
        }
        if (name === "message" && value && value.length < 10) {
          setFieldFeedback(field, "Message must be at least 10 characters.");
          return false;
        }
        if (name === "notes" && value && value.length < 10) {
          setFieldFeedback(field, "Describe your work in at least 10 characters.");
          return false;
        }
        setFieldFeedback(field, "");
        return true;
      }

      form.querySelectorAll("input, textarea, select").forEach(function (field) {
        if (field.type === "hidden" || field.type === "submit") return;
        field.addEventListener("blur", function () {
          validateField(field);
        });
        field.addEventListener("input", function () {
          if (field.classList.contains("is-invalid")) {
            validateField(field);
          }
        });
      });

      form.addEventListener("submit", function (event) {
        let valid = true;
        let firstInvalid = null;
        form.querySelectorAll("input, textarea, select").forEach(function (field) {
          if (field.type === "hidden" || field.type === "submit") return;
          if (!validateField(field)) {
            valid = false;
            if (!firstInvalid) firstInvalid = field;
          }
        });
        if (!valid) {
          event.preventDefault();
          if (firstInvalid) firstInvalid.focus();
          showToast("Please fix the highlighted fields before submitting.", "error");
        }
      });
    });
  }

  /* 5. Dashboard History API Tabs */
  function initDashboardTabs() {
    const tabBar = document.querySelector("[data-history-tabs='dashboard']");
    if (!tabBar) return;
    const links = Array.from(tabBar.querySelectorAll("[data-tab-target]"));
    const panels = Array.from(document.querySelectorAll("[data-tab-panel]"));

    function activate(tabName, pushHistory) {
      let matched = false;
      panels.forEach(function (panel) {
        const show = panel.getAttribute("data-tab-panel") === tabName;
        panel.classList.toggle("d-none", !show);
        if (show) matched = true;
      });
      if (!matched) {
        tabName = "overview";
        panels.forEach(function (panel) {
          panel.classList.toggle("d-none", panel.getAttribute("data-tab-panel") !== "overview");
        });
      }
      links.forEach(function (link) {
        const isActive = link.getAttribute("data-tab-target") === tabName;
        link.classList.toggle("active", isActive);
        link.setAttribute("aria-selected", isActive ? "true" : "false");
      });
      if (pushHistory && window.history && window.history.pushState) {
        const url = new URL(window.location.href);
        url.searchParams.set("view", tabName);
        window.history.pushState({ view: tabName }, "", url.toString());
      }
    }

    links.forEach(function (link) {
      link.addEventListener("click", function (event) {
        event.preventDefault();
        activate(link.getAttribute("data-tab-target"), true);
      });
    });

    window.addEventListener("popstate", function (event) {
      const url = new URL(window.location.href);
      const view = (event.state && event.state.view) || url.searchParams.get("view") || "overview";
      activate(view, false);
    });
  }

  /* 6. Inline task status updates via DRF Fetch API */
  function initInlineTaskStatus() {
    document.querySelectorAll("[data-task-status-select]").forEach(function (select) {
      let previous = select.value;
      select.addEventListener("change", async function () {
        const taskId = select.getAttribute("data-task-status-select");
        const nextStatus = select.value;
        const badge = document.querySelector('[data-task-badge="' + taskId + '"]');
        const row = select.closest("tr");
        const spinner = row ? row.querySelector(".it-status-spinner") : null;
        select.disabled = true;
        if (spinner) spinner.classList.remove("d-none");

        try {
          const updated = await apiRequest("/api/tasks/" + taskId + "/", {
            method: "PATCH",
            body: JSON.stringify({ status: nextStatus }),
          });
          previous = updated.status;
          if (badge) {
            badge.className = "it-badge it-badge-" + updated.status;
            badge.textContent = select.options[select.selectedIndex].text;
          }
          showToast("Task status updated.", "success");
        } catch (err) {
          select.value = previous;
          showToast(err.message || "Could not update task status.", "error");
        } finally {
          select.disabled = false;
          if (spinner) spinner.classList.add("d-none");
        }
      });
    });
  }

  /* 7. Dynamic quick-add task rows on Project Detail (uses DRF POST /api/tasks/) */
  function initDynamicQuickTasks() {
    const form = document.getElementById("it-quick-tasks-form");
    if (!form) return;
    const projectId = form.getAttribute("data-project-id");
    const rowsContainer = document.getElementById("it-quick-task-rows");
    const addRowBtn = document.getElementById("it-add-task-row");
    const submitBtn = document.getElementById("it-quick-tasks-submit");
    const statusBox = document.getElementById("it-quick-tasks-status");
    const taskListBody = document.getElementById("it-project-tasks-tbody");

    function createRow() {
      const row = document.createElement("div");
      row.className = "row g-2 align-items-end mb-2 it-quick-row";
      row.innerHTML =
        '<div class="col-md-5">' +
        '<input type="text" class="form-control form-control-sm" name="quick_title" placeholder="Task title" required maxlength="160">' +
        "</div>" +
        '<div class="col-md-2">' +
        '<select class="form-select form-select-sm" name="quick_priority">' +
        '<option value="low">Low</option>' +
        '<option value="medium" selected>Medium</option>' +
        '<option value="high">High</option>' +
        "</select></div>" +
        '<div class="col-md-3">' +
        '<input type="date" class="form-control form-control-sm" name="quick_due">' +
        "</div>" +
        '<div class="col-md-2 d-grid">' +
        '<button type="button" class="btn btn-outline-secondary btn-sm it-remove-row">Remove</button>' +
        "</div>" +
        '<div class="col-12 d-none it-quick-just-wrap">' +
        '<input type="text" class="form-control form-control-sm" name="quick_justification" placeholder="Required justification for High priority" maxlength="255">' +
        "</div>";

      const prioritySelect = row.querySelector('[name="quick_priority"]');
      const justWrap = row.querySelector(".it-quick-just-wrap");
      const justInput = row.querySelector('[name="quick_justification"]');
      prioritySelect.addEventListener("change", function () {
        const isHigh = prioritySelect.value === "high";
        justWrap.classList.toggle("d-none", !isHigh);
        justInput.required = isHigh;
      });
      row.querySelector(".it-remove-row").addEventListener("click", function () {
        if (rowsContainer.querySelectorAll(".it-quick-row").length > 1) {
          row.remove();
        } else {
          row.querySelector('[name="quick_title"]').value = "";
          row.querySelector('[name="quick_due"]').value = "";
          row.querySelector('[name="quick_justification"]').value = "";
        }
      });
      return row;
    }

    if (addRowBtn) {
      addRowBtn.addEventListener("click", function () {
        rowsContainer.appendChild(createRow());
      });
    }

    rowsContainer.appendChild(createRow());

    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const rows = Array.from(rowsContainer.querySelectorAll(".it-quick-row"));
      const payloads = [];
      for (let i = 0; i < rows.length; i++) {
        const r = rows[i];
        const title = r.querySelector('[name="quick_title"]').value.trim();
        const priority = r.querySelector('[name="quick_priority"]').value;
        const due = r.querySelector('[name="quick_due"]').value || null;
        const justification = r.querySelector('[name="quick_justification"]').value.trim();
        if (!title) continue;
        if (priority === "high" && !justification) {
          statusBox.className = "alert alert-danger py-2 small mt-2 mb-0";
          statusBox.textContent = "High priority task '" + title + "' needs a justification.";
          return;
        }
        payloads.push({
          project: Number(projectId),
          title: title,
          priority: priority,
          priority_justification: justification,
          due_date: due,
          status: "todo",
        });
      }
      if (!payloads.length) {
        statusBox.className = "alert alert-warning py-2 small mt-2 mb-0";
        statusBox.textContent = "Enter at least one task title.";
        return;
      }

      submitBtn.disabled = true;
      const originalText = submitBtn.textContent;
      submitBtn.textContent = "Saving...";
      statusBox.className = "d-none";

      let createdCount = 0;
      try {
        for (let i = 0; i < payloads.length; i++) {
          const task = await apiRequest("/api/tasks/", {
            method: "POST",
            body: JSON.stringify(payloads[i]),
          });
          createdCount += 1;
          if (taskListBody) {
            const emptyRow = taskListBody.querySelector(".it-empty-row");
            if (emptyRow) emptyRow.remove();
            const tr = document.createElement("tr");
            tr.innerHTML =
              '<td><a class="fw-semibold" href="/tasks/' +
              task.id +
              '/">' +
              escapeHtml(task.title) +
              "</a></td>" +
              '<td><span class="it-badge it-badge-' +
              task.status +
              '">' +
              escapeHtml(formatChoice(task.status)) +
              "</span></td>" +
              '<td><span class="it-badge it-badge-' +
              task.priority +
              '">' +
              escapeHtml(formatChoice(task.priority)) +
              "</span></td>" +
              '<td class="text-muted small">' +
              escapeHtml(task.due_date || "—") +
              "</td>" +
              '<td class="text-end"><a class="btn btn-sm btn-outline-secondary" href="/tasks/' +
              task.id +
              '/">Open</a></td>';
            taskListBody.appendChild(tr);
          }
        }
        rowsContainer.innerHTML = "";
        rowsContainer.appendChild(createRow());
        statusBox.className = "alert alert-success py-2 small mt-2 mb-0";
        statusBox.textContent = createdCount + " task(s) created via API.";
        showToast(createdCount + " task(s) added.", "success");
      } catch (err) {
        statusBox.className = "alert alert-danger py-2 small mt-2 mb-0";
        statusBox.textContent = err.message || "Failed to save tasks.";
        showToast(err.message || "Failed to save tasks.", "error");
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = originalText;
      }
    });
  }

  /* 8. Mark notification read via DRF Fetch API */
  function initNotificationActions() {
    document.querySelectorAll("[data-mark-read-api]").forEach(function (btn) {
      btn.addEventListener("click", async function (event) {
        event.preventDefault();
        const id = btn.getAttribute("data-mark-read-api");
        btn.disabled = true;
        try {
          await apiRequest("/api/notifications/" + id + "/mark_read/", { method: "POST" });
          const item = btn.closest("[data-notification-row]");
          if (item) {
            item.classList.remove("fw-semibold");
            item.classList.add("opacity-75");
            const badge = item.querySelector(".it-unread-dot");
            if (badge) badge.remove();
          }
          btn.remove();
          showToast("Marked as read.", "success");
        } catch (err) {
          btn.disabled = false;
          showToast(err.message || "Could not mark notification read.", "error");
        }
      });
    });
  }

  /* 9. Live task list Fetch API filter/search with History API sync */
  function initLiveTaskSearch() {
    const tableBody = document.querySelector("[data-live-tasks-body]");
    const form = document.getElementById("it-task-filter-form");
    if (!tableBody || !form) return;

    const searchInput = form.querySelector('input[name="q"]');
    const loadingEl = document.getElementById("it-tasks-loading");
    let debounceTimer = null;

    async function fetchAndRender() {
      const params = new URLSearchParams(new FormData(form));
      const apiParams = new URLSearchParams();
      const q = params.get("q");
      const status = params.get("status");
      const priority = params.get("priority");
      const project = params.get("project");
      if (q) apiParams.set("search", q);
      if (status) apiParams.set("status", status);
      if (priority) apiParams.set("priority", priority);
      if (project) apiParams.set("project", project);

      if (loadingEl) loadingEl.classList.remove("d-none");
      try {
        const data = await apiRequest("/api/tasks/?" + apiParams.toString());
        if (window.history && window.history.replaceState) {
          const url = new URL(window.location.href);
          url.search = params.toString();
          window.history.replaceState({}, "", url.toString());
        }
        const results = Array.isArray(data.results) ? data.results : [];
        if (!results.length) {
          tableBody.innerHTML =
            '<tr><td colspan="6" class="it-empty">No tasks match the current filters.</td></tr>';
          return;
        }
        tableBody.innerHTML = results
          .map(function (t) {
            return (
              "<tr>" +
              '<td><a class="fw-semibold" href="/tasks/' +
              t.id +
              '/">' +
              escapeHtml(t.title) +
              "</a></td>" +
              '<td class="text-muted small"><a href="/projects/' +
              t.project +
              '/">' +
              escapeHtml(t.project_title) +
              "</a></td>" +
              '<td><div class="d-flex align-items-center gap-2">' +
              '<span class="it-badge it-badge-' +
              t.status +
              '" data-task-badge="' +
              t.id +
              '">' +
              escapeHtml(formatChoice(t.status)) +
              "</span>" +
              '<select class="form-select form-select-sm w-auto" data-task-status-select="' +
              t.id +
              '" aria-label="Change status">' +
              optionTag("todo", "To do", t.status) +
              optionTag("in_progress", "In progress", t.status) +
              optionTag("submitted", "Submitted", t.status) +
              optionTag("completed", "Completed", t.status) +
              "</select>" +
              '<span class="spinner-border spinner-border-sm text-primary d-none it-status-spinner" role="status"></span>' +
              "</div></td>" +
              '<td><span class="it-badge it-badge-' +
              t.priority +
              '">' +
              escapeHtml(formatChoice(t.priority)) +
              "</span></td>" +
              '<td class="text-muted small">' +
              escapeHtml(t.due_date || "—") +
              "</td>" +
              '<td class="text-end"><a class="btn btn-sm btn-outline-secondary" href="/tasks/' +
              t.id +
              '/">Open</a></td>' +
              "</tr>"
            );
          })
          .join("");
        initInlineTaskStatus();
      } catch (err) {
        showToast(err.message || "Unable to filter tasks.", "error");
      } finally {
        if (loadingEl) loadingEl.classList.add("d-none");
      }
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        window.clearTimeout(debounceTimer);
        debounceTimer = window.setTimeout(fetchAndRender, 280);
      });
    }
    form.querySelectorAll("select").forEach(function (sel) {
      sel.addEventListener("change", fetchAndRender);
    });
  }

  /* 10. Interactive API explorer on /api/documentation/ */
  function initApiExplorer() {
    const btn = document.getElementById("it-api-try-btn");
    if (!btn) return;
    const select = document.getElementById("it-api-try-endpoint");
    const output = document.getElementById("it-api-try-output");
    const statusBadge = document.getElementById("it-api-try-status");

    btn.addEventListener("click", async function () {
      const endpoint = select.value;
      btn.disabled = true;
      btn.textContent = "Loading...";
      statusBadge.textContent = "...";
      statusBadge.className = "it-badge";
      output.textContent = "Fetching " + endpoint + "...";

      try {
        const res = await fetch(endpoint, { credentials: "same-origin", headers: { Accept: "application/json" } });
        const text = await res.text();
        let pretty = text;
        try {
          pretty = JSON.stringify(JSON.parse(text), null, 2);
        } catch (_err) {}
        statusBadge.textContent = "HTTP " + res.status;
        statusBadge.className = res.ok ? "it-badge it-badge-completed" : "it-badge it-badge-high";
        output.textContent = pretty;
      } catch (err) {
        statusBadge.textContent = "Error";
        statusBadge.className = "it-badge it-badge-high";
        output.textContent = String(err);
      } finally {
        btn.disabled = false;
        btn.textContent = "Send GET Request";
      }
    });
  }

  function formatChoice(value) {
    return String(value || "")
      .replace(/_/g, " ")
      .replace(/\b\w/g, function (c) {
        return c.toUpperCase();
      });
  }

  function optionTag(value, label, current) {
    return (
      '<option value="' +
      value +
      '"' +
      (value === current ? " selected" : "") +
      ">" +
      label +
      "</option>"
    );
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  document.addEventListener("DOMContentLoaded", function () {
    initPasswordToggles();
    initPasswordStrength();
    initConditionalFields();
    initClientValidation();
    initDashboardTabs();
    initInlineTaskStatus();
    initDynamicQuickTasks();
    initNotificationActions();
    initLiveTaskSearch();
    initApiExplorer();
  });
})();
