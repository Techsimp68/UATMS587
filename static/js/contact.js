document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("contactForm");
  if (!form) return;

  const confirmPanel = document.getElementById("confirmationPanel");
  const confirmSummary = document.getElementById("confirmSummary");
  const sendAnotherBtn = document.getElementById("sendAnotherBtn");

  const nameInput = document.getElementById("contactName");
  const emailInput = document.getElementById("contactEmail");
  const msgInput = document.getElementById("contactMessage");
  const messageHint = document.getElementById("messageHint");
  const readyIndicator = document.getElementById("readyIndicator");
  const submitBtn = document.getElementById("submitBtn");
  const statusDiv = document.getElementById("formStatus");

  const gameFields = document.getElementById("gameFields");
  const appFields = document.getElementById("appFields");
  const ownershipSection = document.getElementById("ownershipSection");
  const ownershipRadios = form.querySelectorAll('input[name="engagement_type"]');
  const ownershipError = document.getElementById("engagementError");
  const pitchRadios = form.querySelectorAll('input[name="idea_type"]');

  const submitUrl = form.dataset.submitUrl || "/submit-contact";
  const emailRegex = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
  const touched = { name: false, email: false, message: false, engagement: false };
  const defaultBtnLabel = submitBtn.textContent.trim();

  function isIdeaPitch() {
    const checked = form.querySelector('input[name="idea_type"]:checked');
    return Boolean(checked && (checked.value === "Game" || checked.value === "Application"));
  }

  function getFieldError(field) {
    if (field === "name") {
      const val = nameInput.value.trim();
      if (!val) return "Please enter your name or handle.";
      if (val.length < 2) return "Name should be at least 2 characters.";
    }
    if (field === "email") {
      const val = emailInput.value.trim();
      if (!val) return "Please enter your email address.";
      if (!emailRegex.test(val)) return "That doesn't look like a valid email address.";
    }
    if (field === "message") {
      const val = msgInput.value.trim();
      if (!val) return "Please add a quick message.";
      if (val.length < 10) {
        const left = 10 - val.length;
        return `Add ${left} more character${left === 1 ? "" : "s"} so we have enough context.`;
      }
    }
    if (field === "engagement" && isIdeaPitch()) {
      const picked = form.querySelector('input[name="engagement_type"]:checked');
      if (!picked) return "Please pick either Paid Build-Out or Passion Project Concept Handoff.";
    }
    return "";
  }

  function applyFieldState(field, forceShow = false) {
    if (field === "engagement") {
      if (!ownershipSection || !ownershipError) return true;
      const err = getFieldError("engagement");
      const showError = Boolean(err && (touched.engagement || forceShow));
      ownershipError.textContent = showError ? err : "";
      ownershipSection.classList.toggle("is-invalid", showError);
      return !err;
    }

    const inputMap = { name: nameInput, email: emailInput, message: msgInput };
    const errMap = {
      name: document.getElementById("nameError"),
      email: document.getElementById("emailError"),
      message: document.getElementById("messageError"),
    };
    const input = inputMap[field];
    const errEl = errMap[field];
    const wrap = input.closest(".field");
    const err = getFieldError(field);
    const showError = Boolean(err && (touched[field] || forceShow));

    errEl.textContent = showError ? err : "";
    input.setAttribute("aria-invalid", showError ? "true" : "false");
    wrap.classList.toggle("is-invalid", showError);
    wrap.classList.toggle("is-valid", !err && input.value.trim().length > 0);
    return !err;
  }

  function syncReadiness() {
    const msgLen = msgInput.value.trim().length;
    if (msgLen < 10) {
      messageHint.textContent = `${msgLen} / 10 min chars`;
      messageHint.classList.remove("is-ready");
    } else {
      messageHint.textContent = `${msgLen} chars · ready`;
      messageHint.classList.add("is-ready");
    }

    const missing = [];
    if (getFieldError("name")) missing.push("name");
    if (getFieldError("email")) missing.push("valid email");
    if (getFieldError("engagement")) missing.push("ownership choice");
    if (getFieldError("message")) missing.push("message");

    if (missing.length === 0) {
      readyIndicator.textContent = "Ready to send";
      readyIndicator.classList.add("is-ready");
    } else {
      readyIndicator.textContent = `Still needed: ${missing.join(", ")}`;
      readyIndicator.classList.remove("is-ready");
    }
  }

  function setStatus(text, kind) {
    statusDiv.textContent = text;
    statusDiv.classList.remove("is-success", "is-error");
    if (kind) statusDiv.classList.add(kind);
  }

  [["name", nameInput], ["email", emailInput], ["message", msgInput]].forEach(([key, el]) => {
    el.addEventListener("blur", () => {
      touched[key] = true;
      applyFieldState(key);
      syncReadiness();
    });
    el.addEventListener("input", () => {
      if (touched[key] || el.closest(".field").classList.contains("is-invalid")) {
        applyFieldState(key);
      }
      syncReadiness();
      setStatus("", "");
    });
  });

  function syncIdeaPanels() {
    if (!gameFields || !appFields) return;
    const checked = form.querySelector('input[name="idea_type"]:checked');
    const val = checked ? checked.value : "General";
    const pitching = val === "Game" || val === "Application";
    gameFields.classList.toggle("hidden", val !== "Game");
    appFields.classList.toggle("hidden", val !== "Application");
    if (ownershipSection) {
      ownershipSection.classList.toggle("hidden", !pitching);
      if (!pitching) {
        ownershipRadios.forEach((r) => (r.checked = false));
        touched.engagement = false;
        applyFieldState("engagement");
      }
    }
    syncReadiness();
  }

  pitchRadios.forEach((r) => r.addEventListener("change", syncIdeaPanels));
  ownershipRadios.forEach((r) =>
    r.addEventListener("change", () => {
      touched.engagement = true;
      applyFieldState("engagement");
      syncReadiness();
      setStatus("", "");
    })
  );

  syncIdeaPanels();
  syncReadiness();

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    setStatus("", "");

    const order = ["name", "email", "engagement", "message"];
    let firstInvalid = null;
    order.forEach((key) => {
      touched[key] = true;
      const ok = applyFieldState(key, true);
      if (!ok && !firstInvalid) {
        firstInvalid =
          key === "name"
            ? nameInput
            : key === "email"
              ? emailInput
              : key === "engagement"
                ? ownershipRadios[0]
                : msgInput;
      }
    });

    syncReadiness();
    if (firstInvalid) {
      firstInvalid.focus();
      setStatus("Please fix the highlighted fields above before sending.", "is-error");
      return;
    }

    const data = Object.fromEntries(new FormData(form).entries());
    data.game_platforms = [...form.querySelectorAll('input[name="game_platforms"]:checked')].map((el) => el.value);
    data.app_platforms = [...form.querySelectorAll('input[name="app_platforms"]:checked')].map((el) => el.value);

    submitBtn.disabled = true;
    submitBtn.textContent = "Sending...";

    try {
      const response = await fetch(submitUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });

      const result = await response.json().catch(() => ({}));

      if (result.success) {
        const s = result.summary || {};
        confirmSummary.textContent = `Thanks, ${s.name || "friend"}! Your ${s.form_type || "message"}${s.topic ? " about " + s.topic : ""} is in our queue. We'll follow up at ${s.email || emailInput.value.trim()}.`;
        form.classList.add("hidden");
        confirmPanel.classList.remove("hidden");
        confirmPanel.focus?.();
      } else if (result.field_errors) {
        Object.entries(result.field_errors).forEach(([field, msg]) => {
          const errEl = document.getElementById(`${field}Error`);
          if (errEl) errEl.textContent = msg;
          const input = form.querySelector(`[name="${field}"]`);
          if (input) input.closest(".field, .ownership-panel")?.classList.add("is-invalid");
        });
        setStatus(result.error || "Please double-check your entries.", "is-error");
      } else {
        setStatus(result.error || "Couldn't send right now. Please try again in a moment.", "is-error");
      }
    } catch (err) {
      setStatus("Connection issue — please check your network and try again.", "is-error");
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = defaultBtnLabel;
    }
  });

  if (sendAnotherBtn) {
    sendAnotherBtn.addEventListener("click", () => {
      form.reset();
      Object.keys(touched).forEach((k) => (touched[k] = false));
      form.querySelectorAll(".field, .ownership-panel").forEach((f) => f.classList.remove("is-valid", "is-invalid"));
      form.querySelectorAll(".field-error").forEach((el) => (el.textContent = ""));
      syncIdeaPanels();
      syncReadiness();
      setStatus("", "");
      confirmPanel.classList.add("hidden");
      form.classList.remove("hidden");
      nameInput.focus();
    });
  }
});
