import assert from "node:assert/strict";
import { test } from "node:test";
import worker from "./index.ts";
import { LIMITS, relay, targetOf } from "./relay.ts";

const SITE = "https://mctop.org";
const TARGET = "https://mcp.example.com/mcp";
const LIST = { jsonrpc: "2.0", id: 1, method: "tools/list", params: {} };
const open = { limit: async () => ({ success: true }) };

type Sent = { url: string; init: RequestInit };

function upstream(...answers: Response[]) {
  const sent: Sent[] = [];
  const send = async (url: string, init: RequestInit) => {
    sent.push({ url, init });
    const answer = answers.shift() ?? Response.json({ jsonrpc: "2.0", id: 1, result: {} });
    return answer;
  };
  return { sent, send };
}

type Ask = { method?: string; body?: string; headers?: Record<string, string> };

function ask({ method = "POST", body = JSON.stringify(LIST), headers = {} }: Ask = {}) {
  return new Request(`${SITE}/relay`, {
    method,
    body: method === "POST" ? body : undefined,
    headers: {
      origin: SITE,
      "sec-fetch-site": "same-origin",
      "content-type": "application/json",
      "x-mctop-target": TARGET,
      "cf-connecting-ip": "203.0.113.9",
      ...headers,
    },
  });
}

test("public https names are accepted", () => {
  for (const url of [TARGET, "https://learn.microsoft.com/api/mcp", "https://bücher.de/mcp", "https://example.com:443/mcp?x=1"]) {
    assert.ok(targetOf(url), url);
  }
});

test("everything that is not a public https name is refused", () => {
  const bad = [
    null, "", "nonsense", "http://example.com/mcp", "ws://example.com", "https://example.com:8443/mcp",
    "https://127.0.0.1/", "https://2130706433/", "https://0x7f.1/", "https://10.0.0.1./", "https://[::1]/", "https://[2606:4700::1]/",
    "https://localhost/", "https://app.localhost/", "https://intranet/", "https://printer.local/", "https://db.internal/",
    "https://nas.home.arpa/", "https://box.lan/", "https://x.onion/", "https://mctop.org/relay", "https://www.mctop.org./",
    "https://user:pass@example.com/", "https://example.123/",
  ];
  for (const url of bad) assert.equal(targetOf(url), null, String(url));
});

test("only POST and DELETE are served", async () => {
  const { sent, send } = upstream();
  for (const method of ["GET", "PUT", "OPTIONS"]) {
    const answer = await relay({ request: ask({ method }), limiter: open, send });
    assert.equal(answer.status, 405, method);
    assert.equal(answer.headers.get("allow"), "POST, DELETE");
  }
  assert.equal(sent.length, 0);
});

test("callers from anywhere but this site are refused", async () => {
  const { sent, send } = upstream();
  const callers = [{ origin: "https://evil.example" }, { origin: "null" }, { origin: "" }, { "sec-fetch-site": "cross-site" }, { "sec-fetch-site": "same-site" }, { "sec-fetch-site": "" }];
  for (const headers of callers) {
    const answer = await relay({ request: ask({ headers }), limiter: open, send });
    assert.equal(answer.status, 403, JSON.stringify(headers));
  }
  assert.equal(sent.length, 0);
});

test("a visitor over the limit gets 429, counted by address", async () => {
  const keys: string[] = [];
  const shut = { limit: async ({ key }: { key: string }) => { keys.push(key); return { success: false }; } };
  const { sent, send } = upstream();
  const answer = await relay({ request: ask(), limiter: shut, send });
  assert.equal(answer.status, 429);
  assert.equal(answer.headers.get("retry-after"), "60");
  await relay({ request: ask({ headers: { "cf-connecting-ip": "2001:db8:1:2:aaaa::1" } }), limiter: shut, send });
  await relay({ request: ask({ headers: { "cf-connecting-ip": "2001:db8:1:2::9" } }), limiter: shut, send });
  assert.deepEqual(keys, ["203.0.113.9", "2001:db8:1:2", "2001:db8:1:2"]);
  assert.equal(sent.length, 0);
});

test("the relay marks its own refusals, and never a server's", async () => {
  const { send } = upstream(new Response("no", { status: 403, headers: { "x-mctop-refused": "1" } }));
  const refused = await relay({ request: ask({ headers: { "x-mctop-target": "https://mcp.example.com:8443/mcp" } }), limiter: open, send });
  assert.equal(refused.headers.get("x-mctop-refused"), "1");
  const passed = await relay({ request: ask(), limiter: open, send });
  assert.equal(passed.status, 403);
  assert.equal(passed.headers.get("x-mctop-refused"), null);
});

test("a refused target is never fetched", async () => {
  const { sent, send } = upstream();
  const answer = await relay({ request: ask({ headers: { "x-mctop-target": "https://127.0.0.1/" } }), limiter: open, send });
  assert.equal(answer.status, 400);
  assert.equal(sent.length, 0);
});

test("the messages the engine sends are forwarded", async () => {
  const messages = [
    { jsonrpc: "2.0", id: 1, method: "server/discover", params: {} },
    { jsonrpc: "2.0", id: 2, method: "initialize", params: {} },
    { jsonrpc: "2.0", method: "notifications/initialized" },
    { jsonrpc: "2.0", method: "notifications/cancelled", params: {} },
    LIST,
    { jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "a", arguments: {} } },
    { jsonrpc: "2.0", id: 4, result: {} },
    { jsonrpc: "2.0", id: "5", result: { roots: [] } },
    { jsonrpc: "2.0", id: 6, error: { code: -32601, message: "method not found" } },
  ];
  for (const message of messages) {
    const { sent, send } = upstream();
    const answer = await relay({ request: ask({ body: JSON.stringify(message) }), limiter: open, send });
    assert.equal(answer.status, 200, JSON.stringify(message));
    assert.deepEqual(JSON.parse(String(sent[0]?.init.body)), message);
  }
});

test("any other body is refused", async () => {
  const { sent, send } = upstream();
  const bodies = [
    "not json", "[]", JSON.stringify([LIST]), "null", "{}",
    JSON.stringify({ jsonrpc: "2.0", id: 1, method: "resources/read" }),
    JSON.stringify({ jsonrpc: "1.0", id: 1, method: "tools/list" }),
    JSON.stringify({ jsonrpc: "2.0", id: 1, result: { roots: [{ uri: "file:///a" }] } }),
    JSON.stringify({ jsonrpc: "2.0", id: 1, result: { roots: [], text: "x" } }),
    JSON.stringify({ jsonrpc: "2.0", id: 1, result: { text: "x" } }),
    JSON.stringify({ jsonrpc: "2.0", id: 1, result: [] }),
    JSON.stringify({ jsonrpc: "2.0", result: {} }),
    JSON.stringify({ jsonrpc: "2.0", id: {}, result: {} }),
    JSON.stringify({ jsonrpc: "2.0", id: 1, result: {}, error: { code: 1, message: "x" } }),
    JSON.stringify({ jsonrpc: "2.0", id: 1, error: "x" }),
    JSON.stringify({ jsonrpc: "2.0", id: 1, error: { code: "1", message: "x" } }),
    JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/list", params: "x" }),
    JSON.stringify({ jsonrpc: "2.0", id: {}, method: "tools/list" }),
  ];
  for (const body of bodies) {
    const answer = await relay({ request: ask({ body }), limiter: open, send });
    assert.equal(answer.status, 400, body);
  }
  assert.equal(sent.length, 0);
});

test("the server receives exactly the body that was checked", async () => {
  const { sent, send } = upstream();
  const body = '{"jsonrpc":"2.0","id":1,"method":"resources/read","method":"tools/list"}';
  await relay({ request: ask({ body }), limiter: open, send });
  assert.equal(sent[0]?.init.body, '{"jsonrpc":"2.0","id":1,"method":"tools/list"}');
});

test("keys outside JSON-RPC never leave", async () => {
  const cases = [
    [{ ...LIST, text: "hello", content: "hello" }, LIST],
    [{ jsonrpc: "2.0", id: 1, result: {}, text: "hello" }, { jsonrpc: "2.0", id: 1, result: {} }],
    [{ jsonrpc: "2.0", id: 1, error: { code: 1, message: "no", data: "hello" }, text: "hello" }, { jsonrpc: "2.0", id: 1, error: { code: 1, message: "no" } }],
    [{ ...LIST, result: { text: "hello" }, error: "hello" }, LIST],
  ];
  for (const [given, want] of cases) {
    const { sent, send } = upstream();
    await relay({ request: ask({ body: JSON.stringify(given) }), limiter: open, send });
    assert.deepEqual(JSON.parse(String(sent[0]?.init.body)), want);
  }
});

test("a body over the cap is refused", async () => {
  const { sent, send } = upstream();
  const body = JSON.stringify({ ...LIST, params: { pad: "x".repeat(LIMITS.request) } });
  const answer = await relay({ request: ask({ body }), limiter: open, send });
  assert.equal(answer.status, 413);
  assert.equal(sent.length, 0);
});

test("only the allowed request headers leave", async () => {
  const { sent, send } = upstream();
  const headers = {
    accept: "application/json, text/event-stream", "mcp-protocol-version": "2025-11-25", "mcp-session-id": "s1",
    "mcp-method": "tools/list", "mcp-name": "a", "mcp-param-region": "eu", "last-event-id": "7",
    cookie: "c=1", authorization: "Bearer x", "x-forwarded-for": "203.0.113.9", referer: `${SITE}/score`,
  };
  await relay({ request: ask({ headers }), limiter: open, send });
  assert.deepEqual([...new Headers(sent[0]?.init.headers).keys()].sort(), [
    "accept", "authorization", "content-type", "last-event-id", "mcp-method", "mcp-name", "mcp-param-region", "mcp-protocol-version", "mcp-session-id", "user-agent",
  ]);
  assert.equal(sent[0]?.init.redirect, "manual");
});

test("only safe response headers come back, and pages cannot be served", async () => {
  const { send } = upstream(new Response("<script>1</script>", { status: 401, headers: { "content-type": "text/html", "set-cookie": "a=1", "mcp-session-id": "s9", location: "https://evil.example" } }));
  const answer = await relay({ request: ask(), limiter: open, send });
  assert.equal(answer.status, 401);
  assert.equal(answer.headers.get("content-type"), "text/plain");
  assert.equal(answer.headers.get("mcp-session-id"), "s9");
  assert.equal(answer.headers.get("set-cookie"), null);
  assert.equal(answer.headers.get("location"), null);
  assert.equal(answer.headers.get("x-content-type-options"), "nosniff");
  assert.equal(answer.headers.get("content-security-policy"), "default-src 'none'; sandbox");
});

test("an event stream arrives before the server finishes", async () => {
  const stream = new TransformStream<Uint8Array, Uint8Array>();
  const writer = stream.writable.getWriter();
  const { send } = upstream(new Response(stream.readable, { headers: { "content-type": "text/event-stream" } }));
  const answer = await relay({ request: ask(), limiter: open, send });
  assert.equal(answer.headers.get("content-type"), "text/event-stream");
  void writer.write(new TextEncoder().encode("data: 1\n\n"));
  const first = await answer.body!.getReader().read();
  assert.equal(new TextDecoder().decode(first.value), "data: 1\n\n");
});

test("a response over the cap is cut off", async () => {
  const big = new Response(new Uint8Array(LIMITS.response + 1), { headers: { "content-type": "application/json" } });
  const { send } = upstream(big);
  const answer = await relay({ request: ask(), limiter: open, send });
  await assert.rejects(answer.arrayBuffer());
});

test("a redirect on the same host is followed, and checked again", async () => {
  const { sent, send } = upstream(new Response(null, { status: 307, headers: { location: "/mcp/" } }));
  const answer = await relay({ request: ask(), limiter: open, send });
  assert.equal(answer.status, 200);
  assert.deepEqual(sent.map((s) => s.url), [TARGET, "https://mcp.example.com/mcp/"]);
});

test("any other redirect is refused", async () => {
  const hops = [
    [307, "https://evil.example/mcp"], [307, "http://mcp.example.com/mcp"], [308, "https://mcp.example.com:8443/"],
    [302, "/mcp/"], [307, ""],
  ] as const;
  for (const [status, location] of hops) {
    const { sent, send } = upstream(new Response(null, { status, headers: location ? { location } : {} }));
    const answer = await relay({ request: ask(), limiter: open, send });
    assert.equal(answer.status, 502, `${status} ${location}`);
    assert.equal(answer.headers.get("x-mctop-refused"), "1");
    assert.equal(sent.length, 1);
  }
});

test("redirects stop after a few hops", async () => {
  const hop = () => new Response(null, { status: 307, headers: { location: "/mcp" } });
  const { sent, send } = upstream(hop(), hop(), hop(), hop(), hop(), hop());
  const answer = await relay({ request: ask(), limiter: open, send });
  assert.equal(answer.status, 502);
  assert.equal(sent.length, LIMITS.hops + 1);
});

test("a server that fails or is too slow gives 502", async () => {
  const answer = await relay({ request: ask(), limiter: open, send: async () => { throw new Error("timed out"); } });
  assert.equal(answer.status, 502);
});

test("a session can be closed", async () => {
  const { sent, send } = upstream(new Response(null, { status: 204 }));
  const answer = await relay({ request: ask({ method: "DELETE", headers: { "mcp-session-id": "s1" } }), limiter: open, send });
  assert.equal(answer.status, 204);
  assert.equal(sent[0]?.init.method, "DELETE");
  assert.equal(sent[0]?.init.body, undefined);
  const without = await relay({ request: ask({ method: "DELETE" }), limiter: open, send });
  assert.equal(without.status, 400);
});

test("every private suffix is refused", () => {
  for (const suffix of ["localhost", "local", "internal", "localdomain", "lan", "intranet", "home", "corp", "home.arpa", "in-addr.arpa", "onion", "test", "invalid"]) {
    assert.equal(targetOf(`https://box.${suffix}/mcp`), null, suffix);
  }
});

test("nothing the relay answers may be stored or read by another site", async () => {
  const cors = { "access-control-allow-origin": "*", "access-control-allow-credentials": "true", "cache-control": "public, max-age=600" };
  const answers = [
    await relay({ request: ask(), limiter: open, send: upstream(Response.json({}, { headers: cors })).send }),
    await relay({ request: ask({ method: "OPTIONS" }), limiter: open, send: upstream().send }),
    await relay({ request: ask({ headers: { origin: "https://evil.example" } }), limiter: open, send: upstream().send }),
  ];
  for (const answer of answers) {
    assert.equal(answer.headers.get("cache-control"), "no-store");
    assert.deepEqual([...answer.headers.keys()].filter((name) => name.startsWith("access-control-")), []);
  }
});

test("a server is given up on in time, and a tool call outlasts the page", { timeout: 2000 }, async (t) => {
  const asked: number[] = [];
  const clock = new AbortController();
  t.mock.method(AbortSignal, "timeout", (ms: number) => { asked.push(ms); return clock.signal; });
  const hangs = (_url: string, init: RequestInit) => new Promise<Response>((_done, fail) => {
    init.signal?.addEventListener("abort", () => fail(new Error("aborted")));
    clock.abort();
  });
  const answer = await relay({ request: ask(), limiter: open, send: hangs });
  assert.equal(answer.status, 502);
  const call = JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "a" } });
  await relay({ request: ask({ body: call }), limiter: open, send: upstream().send });
  assert.deepEqual(asked, [LIMITS.milliseconds, LIMITS.callMilliseconds]);
  assert.ok(LIMITS.callMilliseconds > 30_000);
});

test("the worker sends /relay to the relay and everything else to the assets", async (t) => {
  const fetched: string[] = [];
  t.mock.method(globalThis, "fetch", async (url: string) => { fetched.push(url); return Response.json({}); });
  const env = { RELAY_LIMIT: open, ASSETS: { fetch: async () => new Response("asset") } };
  assert.equal((await worker.fetch(ask(), env)).status, 200);
  assert.deepEqual(fetched, [TARGET]);
  assert.equal(await (await worker.fetch(new Request(`${SITE}/score`), env)).text(), "asset");
  const www = await worker.fetch(new Request("https://www.mctop.org/relay"), env);
  assert.equal(www.headers.get("location"), `${SITE}/relay`);
});

test("a bearer login is passed to the server, and nothing else is", async () => {
  const { sent, send } = upstream();
  await relay({ request: ask({ headers: { authorization: "Bearer abc.DEF-1~+/=" } }), limiter: open, send });
  assert.equal(new Headers(sent[0]?.init.headers).get("authorization"), "Bearer abc.DEF-1~+/=");
  for (const authorization of ["Basic dTpw", "Bearer", "Bearer a b", "abc"]) {
    const answer = await relay({ request: ask({ headers: { authorization } }), limiter: open, send });
    assert.equal(answer.status, 400, authorization);
  }
  assert.equal(sent.length, 1);
});

test("a login does not follow a redirect to another host", async () => {
  const { sent, send } = upstream(new Response(null, { status: 307, headers: { location: "https://other.example.com/mcp" } }));
  assert.equal((await relay({ request: ask({ headers: { authorization: "Bearer t" } }), limiter: open, send })).status, 502);
  assert.equal(sent.length, 1);
});

test("a sign-in challenge comes back under a name browsers do not act on", async () => {
  const { send } = upstream(new Response("no", { status: 401, headers: { "www-authenticate": 'Basic realm="mctop"' } }));
  const answer = await relay({ request: ask(), limiter: open, send });
  assert.equal(answer.headers.get("www-authenticate"), null);
  assert.equal(answer.headers.get("x-mctop-challenge"), 'Basic realm="mctop"');
});
