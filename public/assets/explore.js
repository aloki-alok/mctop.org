import { animate } from "./motion.js";
import { reduce, q, qa } from "./page.js";
import { tablist } from "./tabs.js";

const box = q("[data-xp]");
const list = q("[data-xp-list]", box);
const tools = qa("[data-tool]", list);
const browse = q("[data-xp-browse]", box);
const st = q("[data-xp-st]", box);
const status = q("[data-status]");

const ELAPSED = ["14ms", "9ms", "5ms"];
let cur = 0;

function settle(el) {
  if (!reduce) animate(el, { opacity: [0, 1], y: [6, 0] }, { type: "spring", bounce: 0, duration: 0.35 });
}

function select(i) {
  cur = (i + tools.length) % tools.length;
  tools.forEach((li, k) => {
    li.setAttribute("aria-selected", String(k === cur));
    li.classList.toggle("is-sel", k === cur);
  });
  list.setAttribute("aria-activedescendant", tools[cur].id);
  qa("[data-detail]", box).forEach((d) => { d.hidden = d.dataset.detail !== String(cur); });
  qa("[data-result]", box).forEach((r) => { r.hidden = true; });
  st.textContent = "connected";
  settle(q(`[data-detail="${cur}"]`, box));
}

function call() {
  const result = q(`[data-result="${cur}"]`, box);
  result.hidden = false;
  st.textContent = `done in ${ELAPSED[cur]}`;
  status.textContent = `Called ${tools[cur].textContent}. The result is below the button.`;
  settle(result);
  result.scrollIntoView({ block: "nearest", behavior: reduce ? "auto" : "smooth" });
}

tablist(q("[data-xp-tabs]", box), (tab) => {
  qa("[role=tabpanel]", browse).forEach((panel) => {
    panel.hidden = panel.id !== tab.getAttribute("aria-controls");
  });
});
tools.forEach((li, i) => li.addEventListener("click", () => { select(i); list.focus(); }));
q("[data-xp-call]", box).addEventListener("click", call);

box.addEventListener("keydown", (e) => {
  if (e.target !== list) return;
  const move = { ArrowDown: 1, j: 1, ArrowUp: -1, k: -1 }[e.key];
  if (move) { e.preventDefault(); select(cur + move); }
  if (e.key === "Enter") { e.preventDefault(); call(); }
});
