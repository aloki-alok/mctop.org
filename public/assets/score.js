import { capital, h, plural, shell, within } from "./dom.js";
import { day, forget, past, remember } from "./history.js";
import { logo } from "./logo.js";
import { q, qa } from "./page.js";
import { report } from "./report.js";
import { cost, RANK } from "./rules.js";

const [ask, result, form, error] = ["ask", "result", "form", "error"].map((name) => q(`[data-${name}]`));
const field = q("#sc-url");
const direct = window.fetch.bind(window);
let relayed = "";
let engine;
let run = 0;
let onMethod = () => {};
const CALM = matchMedia("(prefers-reduced-motion: reduce)");
const NARROW = matchMedia("(max-width: 719px)");
const scan = JSON.parse(ask.dataset.scan);
const STEPS = ["Load mctop", "Connect to the server", "Read its tools", "Check each tool"];

window.fetch = (input, init) => {
  const url = typeof input === "string" ? input : input.url;
  if (init?.body instanceof Uint8Array) onMethod(new TextDecoder().decode(init.body));
  if (!relayed || url !== relayed) return direct(input, init);
  const headers = new Headers(init?.headers);
  headers.set("x-mctop-target", url);
  return direct("/relay", { ...init, headers, mode: "same-origin" });
};

const say = (text) => { q("[data-step]").textContent = text; };
const pause = (ms) => new Promise((done) => setTimeout(done, ms));
function counted(response, tell) {
  let read = 0;
  const count = new TransformStream({ transform(chunk, out) { read += chunk.length; tell(Math.min(1, read / Number(ask.dataset.engine))); out.enqueue(chunk); } });
  return new Response(response.body.pipeThrough(count), { status: response.status, headers: { "content-type": "application/wasm" } });
}

let loaded = 0;
let onLoad = () => {};
function load() {
  engine ??= new Promise((done, fail) => {
    const script = h("script", { src: "/assets/wasm_exec.js", onload: done, onerror: () => fail(new Error("The scoring engine did not load.")) });
    document.head.append(script);
  }).then(async () => {
    const go = new window.Go();
    const { instance } = await WebAssembly.instantiateStreaming(direct("/assets/engine.wasm").then((response) => counted(response, (part) => { loaded = part; onLoad(part); })), go.importObject);
    go.run(instance);
  }).catch((reason) => { engine = undefined; throw reason; });
  return engine;
}

async function connect(url, mine) {
  relayed = "";
  try {
    return await within(window.mctopScore(url), 9000);
  } catch (reason) {
    if (mine !== run) throw reason;
    relayed = url;
    return within(window.mctopScore(url), 20000);
  }
}

function clean(text) {
  let value = text.trim();
  if (value && !/^https?:\/\//i.test(value)) value = `https://${value}`;
  try {
    const url = new URL(value);
    return url.hostname.includes(".") || url.hostname === "localhost" ? url.href : "";
  } catch {
    return "";
  }
}

function fail(...content) {
  error.replaceChildren(...content);
  error.hidden = false;
  field.focus();
}

function stage(url) {
  const number = h("p", { class: "sc-num is-idle", "aria-hidden": "true" }, h("span", {}, "100"), h("small", {}, "/ 100"));
  const name = h("p", { class: "sc-name" }, new URL(url).hostname);
  const face = h("div", { class: "sc-face" }, logo(url, new URL(url).hostname, 56));
  const meter = h("i");
  const steps = STEPS.map((text, i) => h("li", {}, h("span", {}, text), i === 0 && h("span", { class: "sc-meter" }, meter)));
  const news = h("div", { class: "sc-news", "aria-hidden": "true" }, h("p", {}, "Every server starts at 100. Each problem takes points off."));
  const side = h("div", { class: "sc-side" }, h("ol", { class: "sc-steps" }, steps), news);
  const wall = h("div", { class: "sc-wall is-waiting", "aria-hidden": "true" }, Array.from({ length: NARROW.matches ? 4 : 6 }, () => h("div", { class: "sc-tile" })));
  const below = h("div", { class: "sc-below" }, wall);
  result.replaceChildren(h("div", { class: "sc-top" }, h("div", {}, h("div", { class: "sc-who" }, face, h("div", {}, name, h("p", { class: "sc-url" }, url))), number), side), below);
  let at = -1;
  return {
    name, face, side, below, wall, news, number,
    set: (value) => { number.firstChild.textContent = String(value); },
    load: (part) => { meter.style.transform = `scaleX(${part})`; },
    step(next) {
      if (next <= at) return;
      at = next;
      steps.forEach((item, i) => { item.className = i < at ? "is-done" : i === at ? "is-now" : ""; });
      if (STEPS[at]) say(STEPS[at]);
    },
  };
}

function tile(tool) {
  return h("div", { class: "sc-tile" }, h("b", {}, tool.name), h("span", { class: "sc-pips" }));
}

function mark(node, list) {
  node.classList.remove("is-now");
  node.classList.add("is-done");
  node.lastChild.append(...(list.length ? list.slice(0, 8).map((f) => h("i", { class: f.severity })) : ["Clear"]));
}

async function inspect(view, data, mine) {
  const findings = data.report.findings;
  const cap = NARROW.matches ? 8 : 24;
  const shown = data.tools.length > cap ? data.tools.slice(0, cap - 1) : data.tools;
  const rest = data.tools.slice(shown.length);
  const jobs = shown.map((tool) => ({ node: tile(tool), tools: [tool] }));
  if (rest.length) jobs.push({ node: tile({ name: `${rest.length} more` }), tools: rest });
  view.wall.classList.remove("is-waiting");
  view.wall.replaceChildren(...jobs.map((job) => job.node));
  view.number.classList.remove("is-idle");
  const beat = Math.max(60, Math.min(420, 2600 / jobs.length));
  let lost = 0;
  await pause(260);
  for (const { node, tools: group } of jobs) {
    if (mine !== run) return;
    node.classList.add("is-now");
    await pause(beat);
    const perTool = group.map((tool) => findings.filter((f) => f.tool === tool.name));
    const list = perTool.flat();
    lost += perTool.reduce((sum, found) => sum + Math.min(100, cost(found)), 0);
    mark(node, list);
    if (!list.length) continue;
    view.set(Math.floor(100 - lost / data.tools.length));
    const worst = list.reduce((a, b) => (RANK[b.severity] > RANK[a.severity] ? b : a));
    view.news.prepend(h("p", { class: "is-new" }, h("span", { class: `sc-sev ${worst.severity}` }, worst.severity), h("span", {}, capital(worst.message))));
    while (view.news.children.length > 2) view.news.lastChild.remove();
  }
  await pause(320);
}

async function score(text) {
  const url = clean(text);
  error.hidden = true;
  if (!url) return fail("That is not a web address. It should look like https://your-server.com/mcp");
  const mine = ++run;
  const go = q("[data-go]");
  field.value = url;
  field.blur();
  const view = stage(url);
  const started = performance.now();
  document.body.classList.add("is-scored");
  result.hidden = false;
  result.setAttribute("aria-busy", "true");
  scrollTo({ top: 0, behavior: "instant" });
  go.setAttribute("aria-busy", "true");
  go.textContent = "Scoring";
  view.step(0);
  view.load(loaded);
  onLoad = view.load;
  try {
    await load();
    if (mine !== run) return;
    view.step(1);
    onMethod = (body) => { if (mine === run && body.includes('"tools/list"')) view.step(2); };
    const data = await connect(url, mine);
    data.tools ??= [];
    if (mine !== run) return;
    view.step(3);
    const took = (performance.now() - started) / 1000;
    if (data.name) view.name.textContent = data.name;
    const label = data.name || new URL(url).hostname;
    view.face.replaceChildren(logo(url, label, 56, data.icons ?? []));
    if (!CALM.matches) await inspect(view, data, mine);
    if (mine !== run) return;
    history.replaceState(null, "", `?url=${encodeURIComponent(url)}`);
    const before = remember({ url, name: data.name || new URL(url).hostname, score: data.report.score, tools: data.tools.length, icon: data.icons?.find((icon) => icon.src?.startsWith("https://"))?.src, at: Date.now() });
    report({ url, data, view, scan, before, took });
    say(`Score ${data.report.score} out of 100`);
    result.focus({ preventScroll: true });
  } catch (reason) {
    if (mine !== run) return;
    const text = String(reason.message ?? reason);
    const login = /401|unauthorized|403|forbidden/i.test(text);
    document.body.classList.remove("is-scored");
    result.hidden = true;
    yours();
    say("");
    fail(
      login ? "This server needs you to sign in first. Score it from your terminal instead:" : "We could not read this server. Check the address, or score it from your terminal:",
      h("code", {}, `mctop lint ${shell(url)}`),
    );
  } finally {
    if (mine === run) {
      result.removeAttribute("aria-busy");
      go.removeAttribute("aria-busy");
      go.textContent = "Score it";
    }
  }
}

form.addEventListener("submit", (event) => { event.preventDefault(); score(field.value); });
field.addEventListener("focus", () => load().catch((reason) => console.info(reason.message)), { once: true });
function yours() {
  const rows = past();
  const box = q("[data-mine]");
  box.hidden = !rows.length;
  if (!rows.length) return;
  const cards = rows.slice(0, 4).map((row) => h("button", { type: "button", onclick: () => score(row.url) }, logo(row.url, row.name, 44, row.icon ? [row.icon] : []), h("b", {}, row.name), h("span", {}, String(row.score)), h("small", {}, `${plural(row.tools, "tool")}, scored ${day(row.at)}`)));
  const clear = h("button", { class: "sc-clear", type: "button", onclick: () => { forget(); yours(); } }, "Clear");
  box.replaceChildren(h("h2", { class: "sc-or" }, "Servers you scored"), h("p", { class: "sc-kept" }, "Kept in this browser only. ", clear), h("div", { class: "sc-cards" }, cards));
}

yours();
qa("[data-example]").forEach((chip) => chip.addEventListener("click", () => score(chip.dataset.example)));
const shared = new URLSearchParams(location.search).get("url");
if (shared) score(shared);
