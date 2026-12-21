document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.querySelector(".site-menu-toggle");
  const nav = document.getElementById("site-navigation");
  if (!toggle || !nav) return;
  const close = () => { nav.classList.remove("is-open"); toggle.setAttribute("aria-expanded", "false"); };
  toggle.addEventListener("click", () => {
    const open = nav.classList.toggle("is-open");
    toggle.setAttribute("aria-expanded", String(open));
  });
  nav.addEventListener("click", (event) => { if (event.target.closest("a")) close(); });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") close(); });
  window.matchMedia("(min-width: 769px)").addEventListener("change", (event) => { if (event.matches) close(); });
});
