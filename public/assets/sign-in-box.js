import { fill, h, shell } from "./dom.js";
import { hasLogin, useLogin } from "./engine.js";
import { logo } from "./logo.js";
import { discover, signIn, SignInError } from "./sign-in.js";

const WINDOW = "popup,width=560,height=760";
const PLAIN = /^[!-~]+$/;
const KEY_ONLY = "We cannot sign you in to this server safely from a web page, so it needs a key from your account.";
const UNREADABLE = "We could not read how this server signs people in. If you have a key, use it here.";

const wrong = (text) => h("p", { class: "si-wrong", role: "alert" }, text);
const promise = () => h("p", { class: "si-promise" }, "Your login stays in this tab until you close or reload it. If the server refuses your browser, or does not answer it, the login passes through mctop.org, which never saves it. Scoring only reads the tool list.");

function terminal(url) {
  return h("details", { class: "si-term" }, h("summary", {}, "Use the terminal instead"),
    h("code", {}, `mctop login ${shell(url)}`), h("code", {}, `mctop lint ${shell(url)}`));
}

function keyForm(use) {
  const input = h("input", { id: "si-key", type: "password", autocomplete: "off", spellcheck: "false", autocapitalize: "off", enterkeyhint: "go", required: true });
  const note = h("div", {});
  const send = (event) => {
    event.preventDefault();
    const key = input.value.trim();
    if (PLAIN.test(key)) return use(key);
    fill(note, wrong("Paste only the key, without spaces or the word Bearer."));
    input.focus();
  };
  return h("form", { class: "si-key", novalidate: true, onsubmit: send }, h("label", { for: "si-key" }, "Key or access token"), h("div", { class: "si-row" }, input, h("button", { type: "submit" }, "Score with this key")), note);
}

function askKey(visit, lead) {
  fill(visit.body, h("p", {}, lead), keyForm(visit.use), promise());
}

function access(visit, plan) {
  const lines = [
    `Check the sign-in page before you approve. It should belong to the same company as ${plan.host}. If it does not, close it.`,
    plan.host !== visit.host && `${visit.host} will receive your ${plan.host} login. Continue only if you trust ${visit.host}.`,
    plan.readOnly && `It asks for reading only: ${plan.scopes.join(", ")}.`,
    !plan.readOnly && (plan.scopes.length ? `This server offers no read-only access. It asks for: ${plan.scopes.join(", ")}.` : "This server does not say what access it gives. Check it on the sign-in page."),
    plan.wide && `The login works for all of ${new URL(plan.resource).host}, not only this address.`,
  ];
  return h("ul", { class: "si-access" }, lines.map((line) => line && h("li", {}, line)));
}

function offer(visit, plan, note) {
  const lead = `Sign in at ${plan.host}, and mctop reads the tool list to score it.`;
  const start = h("button", { type: "button", class: "main", onclick: () => begin(visit, plan) }, "Sign in and score");
  const key = h("button", { type: "button", onclick: () => { askKey(visit, "Paste a key from your account on this server."); visit.body.querySelector("input").focus(); } }, "Use a key");
  fill(visit.body, h("p", {}, lead), access(visit, plan), note && wrong(note), h("div", { class: "sc-acts" }, start, key), promise());
  return start;
}

function openWindow() {
  const popup = window.open("", "", WINDOW);
  if (popup) popup.opener = null;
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

async function look(visit) {
  fill(visit.body, h("p", {}, "Checking how this server signs people in."));
  try {
    const plan = await discover(visit.url);
    if (visit.left.aborted) return;
    if (plan) offer(visit, plan);
    else askKey(visit, KEY_ONLY);
  } catch (reason) {
    if (!visit.left.aborted) askKey(visit, reason instanceof SignInError ? reason.message : UNREADABLE);
  }
}

export function signInBox(box, url, ready) {
  const { hostname: host } = new URL(url);
  const leave = new AbortController();
  const use = (login) => {
    if (leave.signal.aborted) return;
    useLogin(url, login);
    fill(visit.body, h("p", {}, "Checking your login."));
    ready();
  };
  const title = h("h2", { tabindex: "-1" }, hasLogin(url) ? `${host} did not accept that login` : `${host} needs you to sign in`);
  const visit = { url, host, use, left: leave.signal, body: h("div", { class: "si-body", "aria-live": "polite" }) };
  fill(box, h("div", { class: "si-top" }, logo(url, host, 44), title), visit.body, terminal(url));
  box.hidden = false;
  title.focus({ preventScroll: true });
  look(visit);
  return () => leave.abort(new SignInError(""));
}
