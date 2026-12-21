document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("contactForm");
  if (!form) return;
  const ideaCheckbox = document.getElementById("ideaCheckbox");
  const ideaSection = document.getElementById("ideaSection");
  const ideaType = document.getElementById("ideaType");
  const gameFields = document.getElementById("gameFields");
  const appFields = document.getElementById("appFields");
  const status = document.getElementById("formStatus");
  const submit = form.querySelector('button[type="submit"]');

  ideaCheckbox.addEventListener("change", () => {
    ideaSection.classList.toggle("hidden", !ideaCheckbox.checked);
    if (!ideaCheckbox.checked) {
      gameFields.classList.add("hidden");
      appFields.classList.add("hidden");
      ideaType.value = "";
    }
  });
  ideaType.addEventListener("change", () => {
    gameFields.classList.toggle("hidden", ideaType.value !== "Game");
    appFields.classList.toggle("hidden", ideaType.value !== "Application");
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form).entries());
    data.game_platforms = [...form.querySelectorAll('input[name="game_platforms"]:checked')].map(el => el.value);
    data.app_platforms = [...form.querySelectorAll('input[name="app_platforms"]:checked')].map(el => el.value);
    submit.disabled = true;
    status.textContent = "Sending message...";
    status.className = "";
    try {
      const response = await fetch("/submit-contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      if (!response.ok) throw new Error("Message could not be sent.");
      status.textContent = "Message sent successfully!";
      status.className = "message-success";
      form.reset();
      ideaSection.classList.add("hidden");
      gameFields.classList.add("hidden");
      appFields.classList.add("hidden");
    } catch {
      status.textContent = "Could not send your message. Please try again later.";
      status.className = "message-error";
    } finally {
      submit.disabled = false;
    }
  });
});
