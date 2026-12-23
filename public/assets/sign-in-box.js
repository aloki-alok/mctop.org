import { fill, h, shell } from "./dom.js";
import { hasLogin, useLogin } from "./engine.js";
import { logo } from "./logo.js";
import { discover, signIn, SignInError } from "./sign-in.js";

const WINDOW = "popup,width=560,height=760";
const PLAIN = /^[!-~]+$/;
const KEY_ONLY = "This server needs a key. mctop cannot open its sign-in page.";
const UNREADABLE = "We could not read how this server signs people in. If you have a key, use it here.";

const wrong = (text) => h("p", { class: "si-wrong", role: "alert" }, text);
const promise = () => h("p", { class: "si-promise" }, "Your login stays in this tab. It may pass through mctop.org, which never saves it.");

function terminal(url) {
  return h("details", { class: "si-term" }, h("summary", {}, "Use the terminal instead"),
    h("code", {}, `mctop login ${shell(url)}`), h("code", {}, `mctop lint ${shell(url)}`));
}

function keyForm(use) {
  const input = h("input", { id: "si-key", "aria-describedby": "si-hint", type: "password", autocomplete: "off", spellcheck: "false", autocapitalize: "off", enterkeyhint: "go", required: true });
  const note = h("div", {});
  const send = (event) => {
    event.preventDefault();
    const key = input.value.trim();
    if (PLAIN.test(key)) return use(key);
    fill(note, wrong("Paste only the key, without spaces or the word Bearer."));
    input.focus();
  };
  return h("form", { class: "si-key", novalidate: true, onsubmit: send }, h("label", { for: "si-key" }, "Key or access token"), h("p", { class: "si-hint", id: "si-hint" }, "Look for API keys in your account there. A read-only one is enough."), h("div", { class: "si-row" }, input, h("button", { type: "submit" }, "Score with this key")), note);
}

function askKey(visit, lead) {
  fill(visit.body, h("p", {}, lead), promise(), keyForm(visit.use));
}

function details(plan) {
  const access = plan.scopes.length ? `mctop asks for: ${plan.scopes.join(", ")}.` : "This server does not say what access it gives. Its sign-in page may show it.";
  return h("details", { class: "si-term" }, h("summary", {}, "What this login allows"), h("ul", { class: "si-access" },
    h("li", {}, access),
    plan.wide && h("li", {}, `It works for all of ${new URL(plan.resource).host}, not only this address.`),
    h("li", {}, "It is gone when you close or reload this tab. To cut mctop off fully, remove it in your account on that server."),
    h("li", {}, "It passes through mctop.org only if the server refuses your browser, or does not answer it.")));
}

function lead(plan) {
  if (plan.readOnly) return "mctop asks for read access only, to read the tool list.";
  if (plan.scopes.length) return "This server has no read-only login, but scoring only reads the tool list.";
  return "This server does not say what the login allows. Scoring only reads the tool list.";
}

function offer(visit, plan, note) {
  const start = h("button", { type: "button", class: "main", onclick: () => begin(visit, plan) }, "Sign in and score");
  const key = h("button", { type: "button", onclick: () => { askKey(visit, "Paste a key from your account on this server."); visit.body.querySelector("input").focus(); } }, "Use a key");
  fill(visit.body,
    h("p", {}, lead(plan)),
    plan.host !== visit.host && h("p", { class: "si-warn" }, `This server will receive your ${plan.host} login. Continue only if you trust it.`),
    h("p", { class: "si-promise" }, `The next page should belong to the same company as ${plan.host}. If it does not, close it.`), promise(),
    note && wrong(note), h("div", { class: "sc-acts" }, start, key), details(plan));
  return start;
}

function openWindow() {
  const popup = window.open("", "", WINDOW);
  if (!popup) return null;
  popup.opener = null;
  popup.document.title = "Opening the sign-in page";
  popup.document.body.textContent = "Opening the sign-in page";
  return popup;
}

async function begin(visit, plan) {
  const turn = new AbortController();
  const popup = openWindow();
  const acts = h("div", { class: "sc-acts" }, h("button", { type: "button", onclick: () => turn.abort(new SignInError("")) }, "Cancel"));
  fill(visit.body, h("p", {}, popup ? `Finish signing in at ${plan.host} in the other window.` : "Your browser blocked the sign-in window. Open it with the button."), acts, promise());
  const open = (page) => {
    if (popup && !popup.closed) popup.location.replace(page);
    acts.prepend(h("a", { class: popup ? undefined : "main", href: page, target: "_blank", rel: "noopener noreferrer" }, popup ? "Open the window again" : "Open the sign-in page"));
  };
  try {
    visit.use(await signIn(plan, { open, signal: AbortSignal.any([turn.signal, visit.left]) }));
  } catch (reason) {
    popup?.close();
    if (!visit.left.aborted) offer(visit, plan, reason instanceof SignInError ? reason.message : "The sign-in did not work. Try again.").focus();
  }
}

function waitABit(visit, ready) {
  const retry = () => {
    fill(visit.body, h("p", {}, "Trying again."));
    ready();
  };
  fill(visit.body, h("p", {}, "Try again in a minute. Your login is still in this tab."), h("div", { class: "sc-acts" },
    h("button", { type: "button", class: "main", onclick: retry }, "Try again"), h("button", { type: "button", onclick: () => look(visit) }, "Use another login")));
}

function headline(host, url, busy) {
  if (busy) return `We could not reach ${host} just now`;
  return hasLogin(url) ? `${host} did not accept that login` : `${host} needs you to sign in`;
}

async function look(visit) {
  fill(visit.body, h("p", {}, "Finding the sign-in page."));
  try {
    const plan = await discover(visit.url, visit.challenge);
    if (visit.left.aborted) return;
    if (plan) offer(visit, plan);
    else askKey(visit, visit.busy ? UNREADABLE : KEY_ONLY);
  } catch (reason) {
    if (!visit.left.aborted) askKey(visit, reason instanceof SignInError ? reason.message : UNREADABLE);
  }
}

export function signInBox(box, { url, challenge, busy }, ready) {
  const { hostname: host } = new URL(url);
  const leave = new AbortController();
  const use = (login) => {
    if (leave.signal.aborted) return;
    useLogin(url, login);
    fill(visit.body, h("p", {}, "Checking your login."));
    ready();
  };
  const title = h("h2", { tabindex: "-1" }, headline(host, url, busy));
  const visit = { url, challenge, busy, host, use, left: leave.signal, body: h("div", { class: "si-body", "aria-live": "polite" }) };
  fill(box, h("div", { class: "si-top" }, logo(url, host, 44), title), visit.body, terminal(url));
  box.hidden = false;
  title.focus({ preventScroll: true });
  if (busy) waitABit(visit, ready);
  else look(visit);
  return () => leave.abort(new SignInError(""));
}
