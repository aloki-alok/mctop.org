import { h } from "./dom.js";
import { q } from "./page.js";

const DIRECT_MS = 9000;
const RELAY_MS = 20000;
const CHECK_MS = 6000;
const challenges = new Map();
const unreached = new Set();
const direct = window.fetch.bind(window);
let ready;
let relayed = "";
const logins = new Map();
const relayOnly = new Set();

export const engine = { loaded: 0, onLoad: () => {}, onRequest: () => {} };

window.fetch = (input, init) => {
  const url = typeof input === "string" ? input : input.url;
  if (init?.body instanceof Uint8Array) engine.onRequest(new TextDecoder().decode(init.body));
  const login = logins.get(url);
  const isRelayed = relayed !== "" && url === relayed;
  if (!login && !isRelayed) return direct(input, init);
  const headers = new Headers(init?.headers);
  if (login) headers.set("authorization", `Bearer ${login}`);
  if (!isRelayed) return direct(url, { ...init, headers, credentials: "omit", redirect: "error" });
  headers.set("x-mctop-target", url);
  return direct("/relay", { ...init, headers, mode: "same-origin" });
};

function counted(response) {
  const size = Number(q("[data-engine]").dataset.engine);
  let read = 0;
  const count = new TransformStream({ transform(chunk, out) {
    read += chunk.length;
    engine.loaded = Math.min(1, read / size);
    engine.onLoad(engine.loaded);
    out.enqueue(chunk);
  } });
  return new Response(response.body.pipeThrough(count), { status: response.status, headers: { "content-type": "application/wasm" } });
}

function script() {
  return new Promise((done, fail) => {
    document.head.append(h("script", { src: "/assets/wasm_exec.js", onload: done, onerror: () => fail(new Error("The scoring engine did not load.")) }));
  });
}

async function start() {
  await script();
  const go = new window.Go();
  const { instance } = await WebAssembly.instantiateStreaming(direct("/assets/engine.wasm").then(counted), go.importObject);
  go.run(instance);
}

export function load() {
  ready ??= start().catch((reason) => { ready = undefined; throw reason; });
  return ready;
}

export const challengeOf = (url) => challenges.get(url);
export const wasUnreached = (url) => unreached.has(url);
export const hasLogin = (url) => logins.has(url);
export const useLogin = (url, login) => logins.set(url, login);
export const isRefusal = (reason, url) => /unauthorized|forbidden/i.test(String(reason.message ?? reason).replaceAll(url, ""));

async function knock(url, signal, relay) {
  const headers = { "content-type": "application/json", accept: "application/json, text/event-stream" };
  if (hasLogin(url)) headers.authorization = `Bearer ${logins.get(url)}`;
  if (relay) headers["x-mctop-target"] = url;
  const answer = await direct(relay ? "/relay" : url, { method: "POST", headers, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/list" }), credentials: relay ? "same-origin" : "omit", redirect: "error", signal });
  await answer.body?.cancel();
  const challenge = answer.headers.get("x-mctop-challenge");
  if (challenge) challenges.set(url, challenge);
  return { status: answer.status, refused: answer.headers.has("x-mctop-refused") };
}

export async function needsLogin(url) {
  const signal = AbortSignal.timeout(CHECK_MS);
  relayOnly.delete(url);
  unreached.delete(url);
  try {
    const near = await knock(url, signal, false).catch((reason) => { if (signal.aborted) throw reason; return { status: 403 }; });
    if (near.status !== 403) return near.status === 401;
    const { status, refused } = await knock(url, signal, true);
    const isBusy = status >= 500 || status === 429;
    if (isBusy) unreached.add(url);
    if (isBusy || refused) return false;
    if (hasLogin(url)) relayOnly.add(url);
    return status === 401 || status === 403;
  } catch {
    return false;
  }
}

export async function connect(url, wanted) {
  relayed = relayOnly.has(url) ? url : "";
  if (relayed) return window.mctopScore(url, RELAY_MS);
  try {
    return await window.mctopScore(url, DIRECT_MS);
  } catch (reason) {
    if (!wanted() || (hasLogin(url) && isRefusal(reason, url))) throw reason;
    relayed = url;
    return window.mctopScore(url, RELAY_MS);
  }
}
