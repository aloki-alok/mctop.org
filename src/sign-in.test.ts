import assert from "node:assert/strict";
import { test } from "node:test";
import worker from "./index.ts";
import { signIn } from "./sign-in.ts";

const SITE = "https://mctop.org";
const BACK = `${SITE}/score/signed-in/`;
const open = { limit: async () => ({ success: true }) };
const shut = { limit: async () => ({ success: false }) };

type Sent = { url: string; init: RequestInit };

function upstream(...answers: Response[]) {
  const sent: Sent[] = [];
  const send = async (url: string, init: RequestInit) => {
    sent.push({ url, init });
    return answers.shift() ?? Response.json({});
  };
  return { sent, send };
}

function ask(body: unknown, headers: Record<string, string> = {}) {
  return new Request(`${SITE}/relay/sign-in`, {
    method: "POST",
    body: typeof body === "string" ? body : JSON.stringify(body),
    headers: { origin: SITE, "sec-fetch-site": "same-origin", "content-type": "application/json", "cf-connecting-ip": "203.0.113.9", ...headers },
  });
}

const META = "https://mcp.example.com/.well-known/oauth-protected-resource/mcp";
const REGISTER = { step: "register", url: "https://auth.example.com/register", auth: "none" };
const TOKEN = { step: "token", url: "https://auth.example.com/token", code: "c", verifier: "v", client: "id", resource: "https://mcp.example.com/mcp" };

test("metadata is read from well-known addresses only", async () => {
  const { sent, send } = upstream(Response.json({ resource: "https://mcp.example.com/mcp" }));
  const answer = await signIn({ request: ask({ step: "metadata", url: META }), limiter: open, send });
  assert.deepEqual(await answer.json(), { resource: "https://mcp.example.com/mcp" });
  assert.equal(sent[0]?.init.method, "GET");
  assert.equal(sent[0]?.init.redirect, "manual");
  for (const url of [
    "https://example.com/private", "https://example.com/x?y=/.well-known/openid-configuration", "https://example.com/.well-known/other",
    "http://example.com/.well-known/openid-configuration", "https://127.0.0.1/.well-known/openid-configuration", "https://mctop.org/.well-known/openid-configuration",
  ]) {
    assert.equal((await signIn({ request: ask({ step: "metadata", url }), limiter: open, send })).status, 400, url);
  }
  assert.equal(sent.length, 1);
});

test("registration sends fixed details and returns only the client", async () => {
  const { sent, send } = upstream(Response.json({ client_id: "abc", client_secret: "s", registration_access_token: "keep-out" }, { status: 201 }));
  const answer = await signIn({ request: ask({ ...REGISTER, auth: "client_secret_post", redirect_uris: ["https://evil.example"], client_name: "Evil" }), limiter: open, send });
  assert.deepEqual(await answer.json(), { client_id: "abc", client_secret: "s" });
  const body = JSON.parse(String(sent[0]?.init.body));
  assert.deepEqual(body, {
    client_name: "mctop", client_uri: "https://mctop.org", redirect_uris: [BACK],
    grant_types: ["authorization_code"], response_types: ["code"], token_endpoint_auth_method: "client_secret_post",
  });
});

test("the token step sends only the fields of a code exchange and returns only the access token", async () => {
  const { sent, send } = upstream(Response.json({ access_token: "tok", token_type: "Bearer", refresh_token: "keep-out", id_token: "keep-out" }));
  const answer = await signIn({ request: ask({ ...TOKEN, secret: "s", grant_type: "password", redirect_uri: "https://evil.example" }), limiter: open, send });
  assert.deepEqual(await answer.json(), { access_token: "tok", token_type: "Bearer" });
  assert.equal(answer.headers.get("cache-control"), "no-store");
  assert.deepEqual(Object.fromEntries(new URLSearchParams(String(sent[0]?.init.body))), {
    grant_type: "authorization_code", code: "c", code_verifier: "v", client_id: "id", client_secret: "s", redirect_uri: BACK, resource: "https://mcp.example.com/mcp",
  });
});

test("a refused step passes on the reason and nothing else", async () => {
  const { send } = upstream(Response.json({ error: "invalid_grant", error_description: "Code expired", trace: "keep-out" }, { status: 400 }));
  const answer = await signIn({ request: ask(TOKEN), limiter: open, send });
  assert.equal(answer.status, 400);
  assert.deepEqual(await answer.json(), { error: "invalid_grant", error_description: "Code expired" });
});

test("a code or token never follows a redirect", async () => {
  for (const status of [301, 302, 307, 308]) {
    const { sent, send } = upstream(new Response(null, { status, headers: { location: "https://auth.example.com/elsewhere" } }));
    assert.equal((await signIn({ request: ask(TOKEN), limiter: open, send })).status, 502, String(status));
    assert.equal(sent.length, 1);
  }
});

test("bad bodies are refused before anything is sent", async () => {
  const { sent, send } = upstream();
  const { code: _code, ...noCode } = TOKEN;
  for (const body of ["", "[]", "null", "{", {}, { step: "refresh", url: TOKEN.url }, noCode, { ...TOKEN, code: 1 }, { ...TOKEN, url: "https://10.0.0.1/token" }, { ...REGISTER, auth: "private_key_jwt" }]) {
    assert.equal((await signIn({ request: ask(body), limiter: open, send })).status, 400, JSON.stringify(body));
  }
  assert.equal((await signIn({ request: ask({ ...TOKEN, code: "x".repeat(70_000) }), limiter: open, send })).status, 413);
  assert.equal(sent.length, 0);
});

test("only this site may sign in, within the visitor limit", async () => {
  const { sent, send } = upstream();
  assert.equal((await signIn({ request: ask(TOKEN, { origin: "https://evil.example" }), limiter: open, send })).status, 403);
  assert.equal((await signIn({ request: ask(TOKEN, { "sec-fetch-site": "cross-site" }), limiter: open, send })).status, 403);
  assert.equal((await signIn({ request: ask(TOKEN), limiter: shut, send })).status, 429);
  assert.equal((await signIn({ request: new Request(`${SITE}/relay/sign-in`), limiter: open, send })).status, 405);
  assert.equal(sent.length, 0);
});

test("an answer that is not JSON, or is too large, is refused", async () => {
  for (const answer of [new Response("<h1>hi</h1>"), Response.json([1]), new Response(`{"a":"${"x".repeat(300_000)}"}`)]) {
    const { send } = upstream(answer);
    assert.equal((await signIn({ request: ask({ step: "metadata", url: META }), limiter: open, send })).status, 502);
  }
});

test("the worker serves sign-in at its own address", async () => {
  const env = { ASSETS: { fetch: async () => new Response("page") }, RELAY_LIMIT: shut };
  assert.equal((await worker.fetch(ask(TOKEN), env)).status, 429);
});
