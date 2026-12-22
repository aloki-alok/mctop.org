import { h, plural } from "./dom.js";
import { FILES } from "./logo-files.js";
import { logo } from "./logo.js";
import { q, qa } from "./page.js";
import { tablist } from "./tabs.js";

const PAGE = 20;
const VAGUE = /^(mcp|server|api|remote|main|app|admin|account)([-_.]?(mcp|server|api|remote))*$/i;
const root = q("[data-servers]");
const find = q("[data-find]");
const tabs = q(".lb-tabs");
const shown = { all: PAGE, signin: PAGE };
const names = new Intl.Collator("en");
let kind = "known";
let servers;

function openLinkedRow() {
  const row = location.hash.startsWith("#ls-") && q(`#${CSS.escape(location.hash.slice(1))}`);
  if (!row) return;
  row.open = true;
  row.scrollIntoView();
}

const SHARED = /\.(workers\.dev|pages\.dev|vercel\.app|netlify\.app|onrender\.com|railway\.app|fly\.dev|run\.app|herokuapp\.com|azurewebsites\.net|supabase\.co|github\.io|(com?|org|net|gov|ac)\.[a-z]{2})$/;
const site = (address) => {
  const { hostname } = new URL(address);
  return hostname.split(".").slice(SHARED.test(hostname) ? -3 : -2).join(".");
};
const level = (score) => (score >= 97 ? "p-full" : score >= 93 ? "p-high" : score >= 89 ? "p-mid" : "p-low");

function onePerSite(list) {
  const seen = new Set();
  return list.filter((server) => {
    const key = site(server.url);
    return !seen.has(key) && seen.add(key);
  });
}

const official = (server) => Boolean(FILES[new URL(server.url).hostname]);

async function load() {
  const reply = await fetch(root.dataset.servers);
  if (!reply.ok) throw new Error(`The list did not load (${reply.status}).`);
  const data = await reply.json();
  const rows = data.servers.map(([name, url, score, tools]) => ({ name, url, score, tools, text: `${name} ${url}`.toLowerCase() })).filter((row) => URL.canParse(row.url));
  const all = rows.filter((row) => row.score !== null).sort((a, b) => b.score - a.score || names.compare(a.name, b.name));
  const signin = rows.filter((row) => row.score === null).sort((a, b) => names.compare(a.name, b.name));
  return { all, signin, allSites: onePerSite(all), signinSites: onePerSite(signin) };
}

function line(server) {
  const [owner, short = owner] = server.name.split("/");
  const label = VAGUE.test(short) ? owner.split(".").slice(1).reverse().join(".") || owner : short;
  const inside = [logo(server.url, label, 36), h("span", { class: "lb-name" }, h("b", {}, label), h("span", {}, server.url.replace(/^https?:\/\//, "")))];
  if (server.score === null) return h("div", { class: "lb-row" }, inside, h("span", { class: "lb-lock" }, "Needs sign-in"));
  return h("a", { class: "lb-row", href: `/score/?url=${encodeURIComponent(server.url)}` }, inside, h("span", { class: "lb-tools" }, server.tools ? plural(server.tools, "tool") : ""), h("span", { class: `ls-score ${level(server.score)}` }, String(server.score)));
}

function matches(words) {
  const fits = (server) => words.every((word) => server.text.includes(word));
  if (!words.length) return kind === "all" ? servers.allSites : servers.signinSites;
  return (kind === "all" ? [...servers.signin.filter(official), ...servers.all, ...servers.signin.filter((server) => !official(server))] : servers.signin).filter(fits);
}

function draw() {
  if (kind === "known" || !servers) return;
  const words = find.value.toLowerCase().split(/\s+/).filter(Boolean);
  const list = matches(words);
  const note = q(`[data-note="${kind}"]`);
  q(`[data-list="${kind}"]`).replaceChildren(...list.slice(0, shown[kind]).map(line));
  q(`[data-more="${kind}"]`).hidden = list.length <= shown[kind];
  if (list.length) note.textContent = words.length ? `${plural(list.length, "server")} found.` : `One server per site. Search to see all ${servers[kind].length.toLocaleString("en")}.`;
  else note.replaceChildren("No server matches that. ", h("a", { href: "/score/" }, "Score it now"));
}

async function show(next) {
  kind = next;
  if (kind === "known") return;
  if (servers) return draw();
  const note = q(`[data-note="${kind}"]`);
  note.textContent = "Loading the list";
  try {
    servers = await (load.once ??= load());
    draw();
  } catch (reason) {
    load.once = undefined;
    note.replaceChildren(`${reason.message} `, h("button", { type: "button", onclick: () => show(kind) }, "Try again"));
  }
}

let waiting;
find.addEventListener("input", () => {
  clearTimeout(waiting);
  waiting = setTimeout(() => {
    shown.all = shown.signin = PAGE;
    if (kind === "known" && find.value.trim()) q("#lb-all").click();
    else draw();
  }, 180);
});
tablist(tabs, (tab) => {
  qa("[role=tabpanel]", root).forEach((panel) => { panel.hidden = panel.getAttribute("aria-labelledby") !== tab.id; });
  show(tab.dataset.kind);
});
qa("[data-more]").forEach((button) => button.addEventListener("click", () => { shown[kind] += PAGE; draw(); }));
addEventListener("hashchange", openLinkedRow);
openLinkedRow();
