import { animate } from "./motion.js";
import { reduce, q, qa } from "./page.js";
import { tablist } from "./tabs.js";

const box = q("[data-xp]");
const list = q("[data-xp-list]", box);
const tools = qa("[data-tool]", list);
const browse = q("[data-xp-browse]", box);
const out = q("[data-xp-out]", box);
const title = q("[data-xp-title]", box);
const st = q("[data-xp-st]", box);
const status = q("[data-status]");

const TARGET = title.textContent;
const ELAPSED = ["14ms", "9ms", "5ms"];
let cur = 0;
let open = false;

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
  settle(q(`[data-detail="${cur}"]`, box));
}

function call() {
  open = true;
  const name = tools[cur].textContent;
  browse.hidden = true;
  out.hidden = false;
  qa("[data-result]", box).forEach((r) => { r.hidden = r.dataset.result !== String(cur); });
  title.textContent = `${name} result`;
  st.textContent = `done in ${ELAPSED[cur]}`;
  status.textContent = `Called ${name}. The result is showing.`;
  settle(q(`[data-result="${cur}"]`, box));
  q("[data-xp-back]", box).focus();
}

function back() {
  open = false;
  out.hidden = true;
  browse.hidden = false;
  title.textContent = TARGET;
  st.textContent = "connected";
  status.textContent = "Back to the tool list.";
  settle(browse);
  list.focus();
}

tablist(q("[data-xp-tabs]", box), (tab) => {
  qa("[role=tabpanel]", browse).forEach((panel) => {
    panel.hidden = panel.id !== tab.getAttribute("aria-controls");
  });
});
tools.forEach((li, i) => li.addEventListener("click", () => { select(i); list.focus(); }));
q("[data-xp-call]", box).addEventListener("click", call);
q("[data-xp-back]", box).addEventListener("click", back);

box.addEventListener("keydown", (e) => {
  if (open) {
    if (e.key === "Escape") { e.preventDefault(); back(); }
    return;
  }
  if (e.target !== list) return;
  const move = { ArrowDown: 1, j: 1, ArrowUp: -1, k: -1 }[e.key];
  if (move) { e.preventDefault(); select(cur + move); }
  if (e.key === "Enter") { e.preventDefault(); call(); }
});
