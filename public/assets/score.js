import { capital, h, plural, shell } from "./dom.js";
import { challengeOf, connect, engine, hasLogin, isRefusal, load, needsLogin, wasUnreached } from "./engine.js";
import { day, forget, keyed, past, remember } from "./history.js";
import { logo } from "./logo.js";
import { q, qa } from "./page.js";
import { report } from "./report.js";
import { cost, RANK } from "./rules.js";
import { signInBox } from "./sign-in-box.js";

const [ask, result, form, error, login] = ["ask", "result", "form", "error", "login"].map((name) => q(`[data-${name}]`));
const field = q("#sc-url");
let run = 0;
let leaveBox = () => {};
const CALM = matchMedia("(prefers-reduced-motion: reduce)");
const NARROW = matchMedia("(max-width: 719px)");
const scan = JSON.parse(ask.dataset.scan);
const STEPS = ["Load mctop", "Connect to the server", "Read its tools", "Check each tool"];

const say = (text) => { q("[data-step]").textContent = text; };
const pause = (ms) => new Promise((done) => setTimeout(done, ms));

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

function explain(url, reason) {
  if (hasLogin(url) && wasUnreached(url)) return fail("We could not reach this server just now. Try again in a minute. Your login is still in this tab.");
  if (isRefusal(reason, url) && url.startsWith("https://")) {
    openBox(url);
    return;
  }
  fail("We could not read this server. Check the address, or score it from your terminal:", h("code", {}, `mctop lint ${shell(url)}`));
}

function busy(label) {
  const go = q("[data-go]");
  if (label) go.setAttribute("aria-busy", "true");
  else go.removeAttribute("aria-busy");
  go.textContent = label || "Score it";
}

function closeBox() {
  leaveBox();
  document.body.classList.remove("is-asking");
  login.hidden = true;
  login.replaceChildren();
}

function openBox(url) {
  closeBox();
  document.body.classList.replace("is-scored", "is-asking") || document.body.classList.add("is-asking");
  result.hidden = true;
  scrollTo({ top: 0, behavior: "instant" });
  say("");
  busy("");
  leaveBox = signInBox(login, { url, challenge: challengeOf(url) }, () => score(url));
}

async function score(text) {
  const url = clean(text);
  error.hidden = true;
  if (!hasLogin(url)) closeBox();
  if (!url) return fail("That is not a web address. It should look like https://your-server.com/mcp");
  const mine = ++run;
  field.value = url;
  field.blur();
  busy("Checking");
  say("Checking if this server needs a sign-in");
  load().catch((reason) => console.info(reason.message));
  const locked = url.startsWith("https://") && await needsLogin(url);
  if (mine !== run) return;
  if (locked) return openBox(url);
  closeBox();
  await measure(url, mine);
}

async function measure(url, mine) {
  const view = stage(url);
  const started = performance.now();
  document.body.classList.add("is-scored");
  result.hidden = false;
  result.setAttribute("aria-busy", "true");
  scrollTo({ top: 0, behavior: "instant" });
  busy("Scoring");
  view.step(0);
  view.load(engine.loaded);
  engine.onLoad = view.load;
  try {
    await load();
    if (mine !== run) return;
    view.step(1);
    engine.onRequest = (body) => { if (mine === run && body.includes('"tools/list"')) view.step(2); };
    const data = await connect(url, () => mine === run);
    data.tools ??= [];
    if (mine !== run) return;
    view.step(3);
    const took = (performance.now() - started) / 1000;
    if (data.name) view.name.textContent = data.name;
    const label = data.name || new URL(url).hostname;
    view.face.replaceChildren(logo(url, label, 56, data.icons ?? []));
    if (!CALM.matches) await inspect(view, data, mine);
    if (mine !== run) return;
    const hidden = keyed(url);
    history.replaceState(null, "", hidden ? location.pathname : `?url=${encodeURIComponent(url)}`);
    const before = !hidden && remember({ url, name: data.name || new URL(url).hostname, score: data.report.score, tools: data.tools.length, icon: data.icons?.find((icon) => icon.src?.startsWith("https://"))?.src, at: Date.now() });
    report({ url, data, view, scan, before, took });
    say(`Score ${data.report.score} out of 100`);
    result.focus({ preventScroll: true });
  } catch (reason) {
    if (mine !== run) return;
    document.body.classList.remove("is-scored");
    result.hidden = true;
    yours();
    say("");
    explain(url, reason);
  } finally {
    if (mine === run) {
      result.removeAttribute("aria-busy");
      busy("");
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
const shared = new URLSearchParams(location.search || location.hash.slice(1)).get("url");
if (shared) {
  if (URL.canParse(shared) && keyed(shared)) history.replaceState(null, "", location.pathname);
  score(shared);
}
