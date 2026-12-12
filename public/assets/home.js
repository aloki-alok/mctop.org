import { animate, inView, stagger } from "./motion.js";
import { reduce, q, qa } from "./site.js";

const wait = (ms) => new Promise((done) => setTimeout(done, ms));

const CMD = "mctop fix svelte.yaml --model openai:openai/gpt-5.4-mini --runs 20";
const ADD = "You do not need to inspect documentation sections first for this tool; use it directly on the code provided.";
const LINT = 87;
const BEFORE = [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
const PASSED = BEFORE.filter(Boolean).length;
const STALE = "stale";

const SERVERS = {
  svelte: { name: "Svelte MCP 0.0.1", url: "mcp.svelte.dev/mcp", score: 87, meta: "4 tools · about 5662 tokens per agent turn", list: [
    ["medium", "heavy-tool", "svelte-autofixer", "costs about 1513 tokens on every agent turn"],
    ["medium", "heavy-tool", "playground-link", "costs about 1443 tokens on every agent turn"],
    ["low", "no-size-control", "get-documentation", "no argument to choose how much comes back"]] },
  hf: { name: "co.huggingface/mcp 0.5.7", url: "huggingface.co/mcp", score: 91, meta: "3 tools · about 4570 tokens per agent turn", list: [
    ["medium", "heavy-tool", "hf_fs", "costs about 2342 tokens on every agent turn"],
    ["medium", "heavy-tool", "hf_whoami", "costs about 1701 tokens on every agent turn"],
    ["low", "undocumented-params", "hf_fs", "parameters without a description: operations"]] },
  astro: { name: "Astro Docs server 1.0.0", url: "mcp.docs.astro.build/mcp", score: 88, meta: "1 tool · about 80 tokens per agent turn", list: [
    ["low", "old-protocol", "server", "speaks MCP 2025-06-18, the current spec is 2026-07-28"],
    ["low", "deprecated-logging", "server", "advertises MCP logging, which 2026-07-28 deprecates"],
    ["low", "no-annotations", "search_astro_docs", "a client cannot tell reads from writes"]] },
  gitmcp: { name: "GitMCP 1.1.0", url: "gitmcp.io/aloki-alok/mctop", score: 91, meta: "4 tools · about 442 tokens per agent turn", list: [
    ["low", "old-protocol", "server", "speaks MCP 2025-03-26, the current spec is 2026-07-28"],
    ["low", "no-annotations", "search_mctop_code", "a client cannot tell reads from writes"],
    ["low", "no-output-schema", "fetch_mctop_documentation", "an agent parses free text"]] },
  cloudflare: { name: "docs-ai-search 0.5.0", url: "docs.mcp.cloudflare.com/mcp", score: 97, meta: "2 tools · about 445 tokens per agent turn", list: [
    ["low", "undocumented-params", "search_cloudflare_documentation", "parameters without a description: query"],
    ["low", "no-output-schema", "migrate_pages_to_workers_guide", "an agent parses free text"]] },
};

const tui = q("#tui");
const ui = {
  typed: q("[data-typed]", tui),
  add: q("[data-add]", tui),
  pass: q("[data-pass]", tui),
  tag: q("[data-tag]", tui),
  runs: q("[data-runs]", tui),
  del: q(".del", tui),
};
let runId = 0;

function cells() {
  ui.runs.replaceChildren(...BEFORE.map(() => document.createElement("i")));
  return qa("i", ui.runs);
}

function bar(name, pct, duration = 0.8) {
  const el = q(`[data-bar="${name}"]`, tui);
  return animate(el, { clipPath: `inset(0 ${100 - pct}% 0 0)` }, { duration, ease: [0.23, 1, 0.32, 1] });
}

function show(step) {
  const el = q(`[data-step="${step}"]`, tui);
  return animate(el, { opacity: [0, 1], y: [6, 0] }, { type: "spring", bounce: 0, duration: 0.4 });
}

async function type(el, text, ms, live) {
  for (let i = 1; i <= text.length; i += 1) {
    el.textContent = text.slice(0, i);
    await wait(ms);
    live();
  }
}

async function fill(list, pattern, live) {
  for (const [i, cell] of list.entries()) {
    cell.className = pattern[i] ? "p" : "f";
    animate(cell, { scale: [0.4, 1] }, { type: "spring", bounce: 0.3, duration: 0.35 });
    await wait(70);
    live();
  }
}

function count(from, to) {
  return animate(from, to, { duration: 1.1, ease: [0.23, 1, 0.32, 1], onUpdate: (v) => { ui.pass.textContent = `${Math.round(v)}/20`; } });
}

function reset() {
  tui.classList.remove("is-won");
  ui.del.classList.remove("is-struck");
  ui.typed.textContent = "";
  ui.add.textContent = "";
  ui.pass.textContent = "0/20";
  ui.tag.style.opacity = "0";
  qa("[data-step]", tui).forEach((el) => { el.style.opacity = "0"; });
  qa("[data-bar]", tui).forEach((el) => { el.style.clipPath = "inset(0 100% 0 0)"; });
  return cells();
}

function final() {
  const list = cells();
  list.forEach((cell) => { cell.className = "p"; });
  qa("[data-step]", tui).forEach((el) => { el.style.opacity = "1"; });
  qa("[data-bar]", tui).forEach((el) => { el.style.clipPath = el.dataset.bar === "lint" ? `inset(0 ${100 - LINT}% 0 0)` : "inset(0 0% 0 0)"; });
  ui.typed.textContent = CMD;
  ui.add.textContent = ADD;
  ui.pass.textContent = "20/20";
  ui.tag.style.opacity = "1";
  ui.del.classList.add("is-struck");
  tui.classList.add("is-won");
}

async function story(live) {
  bar("lint", LINT, 1.1);
  await type(ui.typed, CMD, 24, live);
  await show("run");
  const list = cells();
  await fill(list, BEFORE, live);
  bar("pass", (PASSED / BEFORE.length) * 100);
  count(0, PASSED);
  await show("before");
  await wait(700); live();
  await show("diff");
  ui.del.classList.add("is-struck");
  await wait(500); live();
  await type(ui.add, ADD, 12, live);
  animate(ui.tag, { opacity: [0, 1], scale: [0.6, 1] }, { type: "spring", bounce: 0.35, duration: 0.45 });
  list.forEach((cell) => { cell.className = ""; });
  await fill(list, BEFORE.map(() => 1), live);
  tui.classList.add("is-won");
  bar("pass", 100, 1.1);
  count(PASSED, BEFORE.length);
  await show("after");
  await wait(350); live();
  await show("ok");
}

async function play() {
  const id = ++runId;
  const live = () => { if (id !== runId) throw new Error(STALE); };
  reset();
  if (reduce) return final();
  try {
    await story(live);
  } catch (err) {
    if (err.message !== STALE) throw err;
  }
}

function finding([level, rule, tool, text]) {
  const li = document.createElement("li");
  const lv = document.createElement("span");
  lv.className = level === "medium" ? "o-warn" : "o-dim";
  lv.textContent = level;
  const head = document.createElement("b");
  head.textContent = `${rule}  ${tool}`;
  const body = document.createElement("span");
  body.textContent = text;
  li.append(lv, head, body);
  return li;
}

function server(key) {
  const s = SERVERS[key];
  q("[data-s-name]").textContent = s.name;
  q("[data-s-url]").textContent = s.url;
  q("[data-s-meta]").textContent = s.meta;
  q("[data-s-score]").textContent = `${s.score}/100`;
  const list = q("[data-s-list]");
  list.replaceChildren(...s.list.map(finding));
  const bar = q("[data-s-bar]");
  if (reduce) {
    bar.style.clipPath = `inset(0 ${100 - s.score}% 0 0)`;
    return;
  }
  animate(bar, { clipPath: ["inset(0 100% 0 0)", `inset(0 ${100 - s.score}% 0 0)`] }, { duration: 0.9, ease: [0.23, 1, 0.32, 1] });
  animate(qa("li", list), { opacity: [0, 1], y: [6, 0] }, { type: "spring", bounce: 0, duration: 0.4, delay: stagger(0.06) });
}

function tabs() {
  const all = qa("[data-srv]");
  all.forEach((tab) => {
    tab.addEventListener("click", () => {
      all.forEach((t) => t.setAttribute("aria-selected", String(t === tab)));
      server(tab.dataset.srv);
    });
  });
  inView(".seen-box", () => server("svelte"), { amount: 0.4 });
}

const STEP_SECONDS = 6.5;
const deck = { cur: 0, auto: !reduce, live: false, held: false, run: null, gen: 0 };

function swapPics(i) {
  qa("[data-pic]").forEach((img) => {
    const on = img.dataset.pic === String(i);
    if (on === img.classList.contains("is-on")) return;
    img.classList.toggle("is-on", on);
    if (!reduce) animate(img, on ? { opacity: [0, 1], scale: [1.05, 1] } : { opacity: [1, 0] }, { type: "spring", bounce: 0, duration: on ? 0.8 : 0.45 });
  });
}

function playPanel(panel) {
  if (reduce) return;
  animate(qa(".ln", panel), { opacity: [0, 1], x: [-8, 0] }, { delay: stagger(0.08, { startDelay: 0.12 }), duration: 0.35, ease: [0.23, 1, 0.32, 1] });
  animate(qa(".s-step h3, .s-copy", panel), { opacity: [0, 1], y: [10, 0] }, { delay: stagger(0.05), type: "spring", bounce: 0, duration: 0.5 });
  animate(qa(".dm i.on", panel), { opacity: [0, 1], scale: [0.3, 1] }, { delay: stagger(0.03, { startDelay: 0.45 }), duration: 0.25 });
}

function showStep(i) {
  deck.cur = i;
  qa("[data-tab]").forEach((tab) => {
    const on = tab.dataset.tab === String(i);
    tab.setAttribute("aria-selected", String(on));
    tab.tabIndex = on ? 0 : -1;
    q(".bar b", tab).style.transform = on && !deck.auto ? "" : "scaleX(0)";
  });
  qa(".s-step").forEach((panel) => {
    const on = panel.dataset.idx === String(i);
    if (on && !panel.classList.contains("is-on")) playPanel(panel);
    panel.classList.toggle("is-on", on);
    panel.inert = !on;
  });
  swapPics(i);
}

function cycle() {
  deck.run?.stop();
  deck.run = null;
  if (!deck.auto || !deck.live || deck.held) return;
  const gen = ++deck.gen;
  deck.run = animate(q(`[data-tab="${deck.cur}"] .bar b`), { scaleX: [0, 1] }, { duration: STEP_SECONDS, ease: "linear" });
  deck.run.finished.then(() => {
    if (gen !== deck.gen) return;
    showStep((deck.cur + 1) % qa("[data-tab]").length);
    cycle();
  });
}

function hold(on) {
  deck.held = on;
  if (!deck.live) return;
  if (!deck.run) return cycle();
  on ? deck.run.pause() : deck.run.play();
}

function choose(i) {
  deck.auto = false;
  deck.gen++;
  deck.run?.stop();
  deck.run = null;
  showStep(i);
}

function stepper() {
  const list = q(".story-tabs");
  const tabs = qa("[data-tab]");
  tabs.forEach((tab) => tab.addEventListener("click", () => choose(Number(tab.dataset.tab))));
  list.addEventListener("keydown", (e) => {
    const move = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!move) return;
    e.preventDefault();
    const next = (deck.cur + move + tabs.length) % tabs.length;
    choose(next);
    tabs[next].focus();
  });
  const box = q(".story");
  box.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") hold(true); });
  box.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") hold(false); });
  box.addEventListener("focusin", () => hold(true));
  box.addEventListener("focusout", () => hold(false));
  inView(box, () => {
    deck.live = true;
    deck.run ? deck.run.play() : cycle();
    return () => { deck.live = false; deck.run?.pause(); };
  }, { amount: 0.5 });
}

function intro() {
  animate(".frame-hero", { y: [48, 0] }, { type: "spring", bounce: 0, duration: 1, delay: 0.25 });
  inView(tui, () => { setTimeout(play, 500); }, { amount: 0.2 });
}

tabs();
stepper();
q("[data-replay]").addEventListener("click", play);

if (reduce) {
  final();
} else {
  intro();
}
