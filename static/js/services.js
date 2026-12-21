document.addEventListener("DOMContentLoaded", () => {
  const target = document.getElementById("typed-text");
  if (!target) return;
  const message = "> Initializing VantaCore Services...\n> Loading: AI & Simulation, Games & Tools, Media & Avatars...\n> Ready.";
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    target.textContent = message;
    return;
  }
  let index = 0;
  function typeNext() {
    if (index >= message.length) return;
    target.textContent += message.charAt(index++);
    window.setTimeout(typeNext, 40);
  }
  typeNext();
});
