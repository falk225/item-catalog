// Open accordion cards on hover, as the 2018 version did. Only on devices with
// a real hover (mouse/trackpad); touch screens keep tap-to-open. A short delay
// stops cards flickering open as the pointer passes over them.
(() => {
  const canHover = window.matchMedia("(hover: hover) and (pointer: fine)");
  const DELAY_MS = 180;

  document.querySelectorAll(".accordion[data-hover-open] .accordion-item").forEach((item) => {
    const panel = item.querySelector(".accordion-collapse");
    if (!panel) return;
    let timer = null;
    item.addEventListener("mouseenter", () => {
      if (!canHover.matches) return;
      timer = window.setTimeout(() => {
        if (!panel.classList.contains("show")) {
          // toggle:false so creating the instance doesn't itself toggle the panel.
          bootstrap.Collapse.getOrCreateInstance(panel, { toggle: false }).show();
        }
      }, DELAY_MS);
    });
    item.addEventListener("mouseleave", () => window.clearTimeout(timer));
  });
})();
