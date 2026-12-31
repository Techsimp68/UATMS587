(() => {
  const section = document.querySelector("[data-project-scroll]");
  const nodes = Array.from(document.querySelectorAll("[data-project-node]"));
  const railDots = Array.from(document.querySelectorAll("[data-jump-index]"));
  const stageRealmLabel = document.getElementById("stageRealmLabel");
  const stageCounter = document.getElementById("stageCounter");
  const hudActiveTitle = document.getElementById("hudActiveTitle");
  const hudPercent = document.getElementById("hudPercent");
  const viewModeToggle = document.getElementById("viewModeToggle");

  if (!section || !nodes.length) return;

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const clamp = (value, min = 0, max = 1) => Math.min(max, Math.max(min, value));
  const pad2 = (num) => String(num).padStart(2, "0");

  let gridMode = prefersReducedMotion;
  let ticking = false;

  function syncModeButton() {
    if (!viewModeToggle) return;
    section.classList.toggle("is-grid-mode", gridMode);
    viewModeToggle.setAttribute("aria-pressed", String(gridMode));
    viewModeToggle.textContent = gridMode ? "Switch to Orbit Scroll" : "Switch to Grid View";
    if (gridMode) {
      nodes.forEach((node) => {
        node.removeAttribute("aria-hidden");
        node.inert = false;
        node.classList.add("is-active");
      });
    } else {
      updateProjectScroll();
    }
  }

  if (viewModeToggle) {
    if (prefersReducedMotion) {
      viewModeToggle.hidden = true;
    } else {
      viewModeToggle.addEventListener("click", () => {
        gridMode = !gridMode;
        syncModeButton();
      });
    }
  }

  function updateProjectScroll() {
    ticking = false;
    if (gridMode || prefersReducedMotion) return;

    const headerHeight = document.querySelector(".site-header")?.offsetHeight || 76;
    const rect = section.getBoundingClientRect();
    const scrollable = Math.max(1, section.offsetHeight - (window.innerHeight - headerHeight));
    const progress = clamp((headerHeight - rect.top) / scrollable);
    const exactIndex = progress * (nodes.length - 1);
    const activeIndex = Math.round(exactIndex);

    section.style.setProperty("--project-progress", progress.toFixed(4));

    if (hudPercent) {
      hudPercent.textContent = `${Math.round(progress * 100)}%`;
    }

    const isCompact = window.innerWidth <= 820;

    nodes.forEach((node, index) => {
      const delta = index - exactIndex;
      const distance = Math.abs(delta);
      const focus = clamp(1 - distance);
      const side = index % 2 === 0 ? -1 : 1;

      const xSpread = isCompact ? 110 : 320;
      const ySpread = isCompact ? 150 : 195;
      const x = side * distance * xSpread + delta * (isCompact ? -35 : -85);
      const y = delta * ySpread;
      const rotate = delta * -5.5;
      const scale = 0.72 + focus * 0.31;
      const opacity = clamp(1 - distance * 0.82, 0, 1);
      const blur = distance > 1.05 ? 7 : distance * 2.2;

      node.style.transform = `translate3d(calc(-50% + ${x.toFixed(1)}px), calc(-50% + ${y.toFixed(1)}px), 0) scale(${scale.toFixed(3)}) rotate(${rotate.toFixed(2)}deg)`;
      node.style.opacity = opacity.toFixed(3);
      node.style.filter = blur > 0.15 ? `blur(${blur.toFixed(2)}px)` : "none";
      node.style.zIndex = String(10 - Math.round(distance * 2));

      const isActive = index === activeIndex;
      node.classList.toggle("is-active", isActive);
      node.setAttribute("aria-hidden", isActive ? "false" : "true");
      node.inert = !isActive;
    });

    railDots.forEach((dot, idx) => {
      dot.classList.toggle("is-active", idx === activeIndex);
    });

    const activeNode = nodes[activeIndex];
    if (activeNode) {
      const title = activeNode.querySelector("h3")?.textContent || "";
      const realm = activeNode.dataset.realm || "Orbit";
      if (stageRealmLabel) stageRealmLabel.textContent = `${realm} Sector`;
      if (stageCounter) {
        stageCounter.textContent = `Stop ${pad2(activeIndex + 1)} / ${pad2(nodes.length)} — Scroll or click any node on the right to jump.`;
      }
      if (hudActiveTitle) hudActiveTitle.textContent = title;
    }
  }

  function requestUpdate() {
    if (ticking || gridMode || prefersReducedMotion) return;
    ticking = true;
    window.requestAnimationFrame(updateProjectScroll);
  }

  railDots.forEach((dot) => {
    dot.addEventListener("click", () => {
      const idx = Number(dot.dataset.jumpIndex);
      if (Number.isNaN(idx) || gridMode) return;
      const headerHeight = document.querySelector(".site-header")?.offsetHeight || 76;
      const sectionTop = section.getBoundingClientRect().top + window.scrollY;
      const scrollable = Math.max(1, section.offsetHeight - (window.innerHeight - headerHeight));
      const targetProgress = nodes.length > 1 ? idx / (nodes.length - 1) : 0;
      const targetY = sectionTop - headerHeight + targetProgress * scrollable;
      window.scrollTo({ top: targetY, behavior: prefersReducedMotion ? "auto" : "smooth" });
    });
  });

  window.addEventListener("scroll", requestUpdate, { passive: true });
  window.addEventListener("resize", requestUpdate);
  syncModeButton();
  if (!gridMode) updateProjectScroll();
})();
