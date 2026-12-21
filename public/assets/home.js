import { q, qa } from "./site.js";

function cards() {
  const hits = qa("[data-card]");
  if (!hits.length) return;

  function open(hit) {
    hits.forEach((item) => {
      const on = item === hit;
      item.closest(".card").classList.toggle("open", on);
      item.setAttribute("aria-expanded", String(on));
    });
  }

  hits.forEach((hit) => {
    const card = hit.closest(".card");
    hit.addEventListener("click", () => open(hit));
    hit.addEventListener("focus", () => open(hit));
    card.addEventListener("pointerenter", (e) => {
      if (e.pointerType === "mouse") open(hit);
    });
  });
}

function tabs(listSel, tabSel, panelSel, key) {
  const tabs = qa(tabSel);
  const panels = qa(panelSel);
  if (!tabs.length) return;

  function show(id) {
    tabs.forEach((tab) => {
      const on = tab.dataset[key] === id;
      tab.setAttribute("aria-selected", String(on));
      tab.tabIndex = on ? 0 : -1;
    });
    panels.forEach((panel) => {
      const on = panel.dataset[key === "demo" ? "panel" : "seenPanel"] === id;
      panel.classList.toggle("is-on", on);
      panel.hidden = !on;
    });
  }

  tabs.forEach((tab) => tab.addEventListener("click", () => show(tab.dataset[key])));
  q(listSel).addEventListener("keydown", (e) => {
    const move = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!move) return;
    e.preventDefault();
    const i = tabs.findIndex((tab) => tab.getAttribute("aria-selected") === "true");
    const next = tabs[(i + move + tabs.length) % tabs.length];
    show(next.dataset[key]);
    next.focus();
  });
}

function copyLabel() {
  const btn = q(".dock .copy");
  if (!btn) return;
  btn.addEventListener("click", () => {
    btn.textContent = "Copied";
    setTimeout(() => { btn.textContent = "Copy"; }, 1400);
  });
}

cards();
tabs(".demo-tabs", "[data-demo]", "[data-panel]", "demo");
tabs(".seen-tabs", "[data-seen]", "[data-seen-panel]", "seen");
copyLabel();
