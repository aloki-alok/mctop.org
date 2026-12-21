import { q, qa } from "./site.js";

function demo() {
  const tabs = qa("[data-demo]");
  const panels = qa("[data-panel]");
  if (!tabs.length) return;

  function show(key) {
    tabs.forEach((tab) => {
      const on = tab.dataset.demo === key;
      tab.setAttribute("aria-selected", String(on));
      tab.tabIndex = on ? 0 : -1;
    });
    panels.forEach((panel) => {
      const on = panel.dataset.panel === key;
      panel.classList.toggle("is-on", on);
      panel.hidden = !on;
    });
  }

  tabs.forEach((tab) => tab.addEventListener("click", () => show(tab.dataset.demo)));
  q(".demo-tabs").addEventListener("keydown", (e) => {
    const move = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!move) return;
    e.preventDefault();
    const i = tabs.findIndex((tab) => tab.getAttribute("aria-selected") === "true");
    const next = tabs[(i + move + tabs.length) % tabs.length];
    show(next.dataset.demo);
    next.focus();
  });
}

demo();
