import { animate } from "./motion.js";
import { reduce, q, qa } from "./site.js";

const box = q("[data-xp]");
const list = q("[data-xp-list]", box);
const tools = qa("[data-tool]", list);
const browse = q("[data-xp-browse]", box);
const out = q("[data-xp-out]", box);
const title = q("[data-xp-title]", box);
const st = q("[data-xp-st]", box);
const keys = q("[data-xp-keys]", box);
const status = q("[data-status]");

const TARGET = title.textContent;
const BROWSE_KEYS = keys.innerHTML;
const RESULT_KEYS = '<span><kbd>t</kbd>json</span><span><kbd>y</kbd>copy</span><span><kbd>r</kbd>run again</span><span class="end"><kbd>esc</kbd>back</span>';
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
  title.textContent = `${name} → result`;
  st.innerHTML = `<span class="o-ok">✓</span> ${ELAPSED[cur]}`;
  keys.innerHTML = RESULT_KEYS;
  status.textContent = `Called ${name}. The result is showing.`;
  settle(q(`[data-result="${cur}"]`, box));
  q("[data-xp-back]", box).focus();
}

function back() {
  open = false;
  out.hidden = true;
  browse.hidden = false;
  title.textContent = TARGET;
  st.innerHTML = '<span class="o-ok">connected</span>';
  keys.innerHTML = BROWSE_KEYS;
  status.textContent = "Back to the tool list.";
  settle(browse);
  list.focus();
}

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
