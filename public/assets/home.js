import { q, qa } from "./site.js";

function cards() {
  const all = qa("[data-card]");
  if (!all.length) return;

  function open(card) {
    all.forEach((item) => {
      const on = item === card;
      item.classList.toggle("open", on);
      item.setAttribute("aria-expanded", String(on));
    });
  }

  all.forEach((card) => {
    card.addEventListener("click", () => open(card));
    card.addEventListener("focus", () => open(card));
    card.addEventListener("pointerenter", (e) => {
      if (e.pointerType === "mouse") open(card);
    });
    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        open(card);
      }
    });
  });
}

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

function copyLabel() {
  const btn = q(".dock .copy");
  if (!btn) return;
  btn.addEventListener("click", () => {
    btn.textContent = "Copied";
    setTimeout(() => { btn.textContent = "Copy"; }, 1400);
  });
}

cards();
demo();
copyLabel();
