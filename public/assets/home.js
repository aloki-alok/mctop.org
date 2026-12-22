import { keyed } from "./history.js";
import { q, qa } from "./page.js";
import { tablist } from "./tabs.js";

function cards() {
  const hits = qa("[data-card]");
  hits.forEach((hit) => {
    hit.addEventListener("click", () => {
      const opening = hit.getAttribute("aria-expanded") !== "true";
      hits.forEach((item) => {
        const on = opening && item === hit;
        item.closest(".card").classList.toggle("open", on);
        item.setAttribute("aria-expanded", String(on));
      });
    });
  });
}

function panels() {
  qa(".demo-tabs, .seen-tabs, .mcp-tools").forEach((list) => {
    const ids = qa("[role=tab]", list).map((tab) => tab.getAttribute("aria-controls"));
    tablist(list, (tab) => {
      ids.forEach((id) => {
        q(`#${id}`).hidden = id !== tab.getAttribute("aria-controls");
      });
    });
  });
  qa("[data-show-tab]").forEach((link) => {
    link.addEventListener("click", () => q(`#${link.dataset.showTab}`).click());
  });
}

function ask() {
  const form = q(".ask");
  form.addEventListener("submit", (event) => {
    const { value } = q("input", form);
    if (!URL.canParse(value) || !keyed(value)) return;
    event.preventDefault();
    location.assign(`/score/#url=${encodeURIComponent(value)}`);
  });
}

cards();
panels();
ask();
