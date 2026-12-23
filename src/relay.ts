export const LIMITS = { request: 64 * 1024, response: 4 * 1024 * 1024, milliseconds: 25_000, callMilliseconds: 35_000, hops: 3 } as const;

export type Limiter = { limit(options: { key: string }): Promise<{ success: boolean }> };
export type Send = (url: string, init: RequestInit) => Promise<Response>;

const OWN_DOMAIN = "mctop.org";
const PRIVATE_SUFFIXES = ["localhost", "local", "internal", "localdomain", "lan", "intranet", "home", "corp", "arpa", "onion", "test", "invalid"];
const PUBLIC_NAME = /^(?:[a-z0-9_-]{1,63}\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})$/;
const METHODS = new Set(["server/discover", "initialize", "notifications/initialized", "notifications/cancelled", "tools/list", "tools/call"]);
const REQUEST_HEADERS = new Set(["accept", "authorization", "content-type", "last-event-id", "mcp-protocol-version", "mcp-session-id", "mcp-method", "mcp-name"]);
const BEARER = /^Bearer [!-~]+$/;
const REQUEST_HEADER_PREFIX = "mcp-param-";
const RESPONSE_HEADERS = ["mcp-session-id", "mcp-protocol-version"];
const RESPONSE_TYPES = new Set(["application/json", "text/event-stream"]);
const ALLOWED_METHODS = "POST, DELETE";

const isUnder = (host: string, domain: string) => host === domain || host.endsWith(`.${domain}`);

export function targetOf(value: string | null): URL | null {
  if (!value || !URL.canParse(value)) return null;
  const url = new URL(value);
  const host = url.hostname.replace(/\.$/, "");
  const isPlainHttps = url.protocol === "https:" && !url.port && !url.username && !url.password;
  const isPublic = PUBLIC_NAME.test(host) && !PRIVATE_SUFFIXES.some((suffix) => isUnder(host, suffix)) && !isUnder(host, OWN_DOMAIN);
  return isPlainHttps && isPublic ? url : null;
}

export function refuse(status: number, reason: string, headers: Record<string, string> = {}): Response {
  return new Response(reason, { status, headers: { "content-type": "text/plain", "cache-control": "no-store", "x-mctop-refused": "1", ...headers } });
}

function visitorKey(address: string): string {
  if (!address.includes(":")) return address;
  const [head = "", tail] = address.split("::");
  const front = head ? head.split(":") : [];
  const back = tail ? tail.split(":") : [];
  const gap = tail === undefined ? [] : Array<string>(Math.max(0, 8 - front.length - back.length)).fill("0");
  return [...front, ...gap, ...back].slice(0, 4).join(":");
}

export async function readCapped(source: Request | Response, cap: number): Promise<string | null> {
  const decoder = new TextDecoder();
  let text = "";
  let size = 0;
  const reader = source.body?.getReader();
  while (reader) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > cap) {
      await reader.cancel();
      return null;
    }
    text += decoder.decode(value, { stream: true });
  }
  return text + decoder.decode();
}

export type Fields = Record<string, unknown>;

export const isFields = (value: unknown): value is Fields => typeof value === "object" && value !== null && !Array.isArray(value);
const isId = (value: unknown): value is string | number => typeof value === "string" || typeof value === "number";
const hasOnly = (value: Fields, key: string) => Object.keys(value).every((name) => name === key);

function request({ id, method, params }: Fields): Fields | null {
  if (typeof method !== "string" || !METHODS.has(method)) return null;
  if (id !== undefined && !isId(id)) return null;
  if (params !== undefined && !isFields(params)) return null;
  return { jsonrpc: "2.0", id, method, params };
}

function reply({ id, result, error }: Fields): Fields | null {
  if (!isId(id) || (result === undefined) === (error === undefined)) return null;
  if (error !== undefined) {
    if (!isFields(error) || !Number.isInteger(error.code) || typeof error.message !== "string") return null;
    return { jsonrpc: "2.0", id, error: { code: error.code, message: error.message } };
  }
  if (!isFields(result) || !hasOnly(result, "roots")) return null;
  const hasNoRoots = !("roots" in result) || (Array.isArray(result.roots) && result.roots.length === 0);
  return hasNoRoots ? { jsonrpc: "2.0", id, result } : null;
}

function checkedMessage(text: string): Fields | null {
  try {
    const message: unknown = JSON.parse(text);
    if (!isFields(message) || message.jsonrpc !== "2.0") return null;
    return "method" in message ? request(message) : reply(message);
  } catch (error) {
    if (error instanceof SyntaxError) return null;
    throw error;
  }
}

function forwardedHeaders(incoming: Headers): Headers {
  const headers = new Headers({ "user-agent": "mctop-relay (+https://mctop.org)" });
  for (const [name, value] of incoming) {
    if (REQUEST_HEADERS.has(name) || name.startsWith(REQUEST_HEADER_PREFIX)) headers.set(name, value);
  }
  return headers;
}

async function sendOnOneHost(first: URL, init: RequestInit, send: Send): Promise<Response | null> {
  let url = first;
  for (let hop = 0; hop <= LIMITS.hops; hop++) {
    const answer = await send(url.href, init);
    if (answer.status < 300 || answer.status >= 400) return answer;
    await answer.body?.cancel();
    const location = answer.headers.get("location");
    const keepsMethod = answer.status === 307 || answer.status === 308;
    const next = keepsMethod && location && URL.canParse(location, url) ? targetOf(new URL(location, url).href) : null;
    if (!next || next.hostname !== first.hostname) break;
    url = next;
  }
  return null;
}

function capped(body: ReadableStream<Uint8Array>, cap: number): ReadableStream<Uint8Array> {
  let size = 0;
  return body.pipeThrough(
    new TransformStream<Uint8Array, Uint8Array>({
      transform(chunk, out) {
        size += chunk.byteLength;
        if (size > cap) out.error(new Error("response too large"));
        else out.enqueue(chunk);
      },
    }),
  );
}

function returned(answer: Response): Response {
  const headers = new Headers({
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "content-security-policy": "default-src 'none'; sandbox",
  });
  const type = answer.headers.get("content-type")?.split(";")[0]?.trim().toLowerCase() ?? "";
  headers.set("content-type", RESPONSE_TYPES.has(type) ? type : "text/plain");
  for (const name of RESPONSE_HEADERS) {
    const value = answer.headers.get(name);
    if (value) headers.set(name, value);
  }
  const challenge = answer.headers.get("www-authenticate");
  if (challenge) headers.set("x-mctop-challenge", challenge);
  return new Response(answer.body && capped(answer.body, LIMITS.response), { status: answer.status, headers });
}

export async function refusedCaller(request: Request, limiter: Limiter): Promise<Response | null> {
  const sameOrigin = request.headers.get("origin") === new URL(request.url).origin && request.headers.get("sec-fetch-site") === "same-origin";
  if (!sameOrigin) return refuse(403, "only this site may use the relay");

  const { success } = await limiter.limit({ key: visitorKey(request.headers.get("cf-connecting-ip") ?? "") });
  if (!success) return refuse(429, "too many requests, wait a minute", { "retry-after": "60" });
  return null;
}

export async function relay({ request, limiter, send }: { request: Request; limiter: Limiter; send: Send }): Promise<Response> {
  const { method } = request;
  if (method !== "POST" && method !== "DELETE") return refuse(405, "method not allowed", { allow: ALLOWED_METHODS });

  const refused = await refusedCaller(request, limiter);
  if (refused) return refused;

  const target = targetOf(request.headers.get("x-mctop-target"));
  if (!target) return refuse(400, "the target must be a public https address");
  const login = request.headers.get("authorization");
  if (login !== null && !BEARER.test(login)) return refuse(400, "only a bearer login is passed on");

  const init: RequestInit = { method, headers: forwardedHeaders(request.headers), redirect: "manual" };
  let patience: number = LIMITS.milliseconds;
  if (method === "POST") {
    const text = await readCapped(request, LIMITS.request);
    if (text === null) return refuse(413, "request too large");
    const message = checkedMessage(text);
    if (message === null) return refuse(400, "not a message the relay forwards");
    if (message.method === "tools/call") patience = LIMITS.callMilliseconds;
    init.body = JSON.stringify(message);
  } else if (!request.headers.has("mcp-session-id")) {
    return refuse(400, "no session to close");
  }

  init.signal = AbortSignal.timeout(patience);
  try {
    const answer = await sendOnOneHost(target, init, send);
    return answer ? returned(answer) : refuse(502, "the server redirected somewhere the relay does not go");
  } catch (error) {
    if (error instanceof Error) return refuse(502, "the server did not answer");
    throw error;
  }
}
