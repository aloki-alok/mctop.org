import { h } from "./dom.js";
import { q } from "./page.js";

const DIRECT_MS = 9000;
const RELAY_MS = 20000;
const direct = window.fetch.bind(window);
let ready;
let relayed = "";
const logins = new Map();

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

export const hasLogin = (url) => logins.has(url);
export const useLogin = (url, login) => logins.set(url, login);
export const forgetLogin = (url) => logins.delete(url);
export const isRefusal = (reason, url) => /unauthorized|forbidden/i.test(String(reason.message ?? reason).replaceAll(url, ""));

export async function connect(url, wanted) {
  relayed = "";
  try {
    return await window.mctopScore(url, DIRECT_MS);
  } catch (reason) {
    if (!wanted() || (hasLogin(url) && isRefusal(reason, url))) throw reason;
    relayed = url;
    return window.mctopScore(url, RELAY_MS);
  }
}
