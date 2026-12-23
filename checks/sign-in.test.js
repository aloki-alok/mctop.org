import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { codeFrom, covers, discover, leastAccess } from "../public/assets/sign-in.js";

const SERVER = "https://mcp.shop.example/mcp";
const AUTH = "https://login.shop.example";
const real = globalThis.fetch;
afterEach(() => { globalThis.fetch = real; });

function provider({ about = {}, server = {} } = {}) {
  const pages = {
    "/.well-known/oauth-protected-resource/mcp": { resource: SERVER, authorization_servers: [AUTH], ...about },
    "/.well-known/oauth-authorization-server": { issuer: AUTH, authorization_endpoint: `${AUTH}/authorize`, token_endpoint: `${AUTH}/token`, registration_endpoint: `${AUTH}/register`, code_challenge_methods_supported: ["S256"], authorization_response_iss_parameter_supported: true, ...server },
  };
  globalThis.fetch = async (path, init) => {
    if (path === "/relay") return new Response("", { status: 401 });
    const page = pages[new URL(JSON.parse(init.body).url).pathname];
    return page ? Response.json(page) : new Response("{}", { status: 404 });
  };
}

test("a login for one address or the ones under it is accepted, and no other", () => {
  assert.ok(covers(SERVER, SERVER));
  assert.ok(covers("https://mcp.shop.example", SERVER));
  assert.ok(!covers("https://mcp.shop.example/other", SERVER));
  assert.ok(!covers("https://mcp.shop.example/mc", SERVER));
  assert.ok(!covers("https://mcp.victim.example/mcp", SERVER));
});

test("only reading is asked for when the server offers it", () => {
  assert.deepEqual(leastAccess("read write", []), { scopes: ["read"], readOnly: true });
  assert.deepEqual(leastAccess(undefined, ["orders:read", "admin:org:read", "orders:write"]), { scopes: ["orders:read"], readOnly: true });
});

test("a long list of permissions is never asked for as a whole", () => {
  assert.deepEqual(leastAccess(undefined, ["a", "b", "c", "d"]), { scopes: [], readOnly: false });
});

test("access that can change things is never called read-only", () => {
  assert.deepEqual(leastAccess(undefined, ["omnidim:all"]), { scopes: ["omnidim:all"], readOnly: false });
  for (const change of ["write", "admin", "delete", "manage", "send", "create", "update", "edit", "modify", "execute"]) assert.equal(leastAccess(undefined, [`threads:${change}:read`]).readOnly, false, change);
});

test("a permission entry is read word by word", () => {
  assert.deepEqual(leastAccess(undefined, ["repo read"]), { scopes: ["read"], readOnly: true });
  assert.equal(leastAccess(undefined, ["mail.read.send"]).readOnly, false);
  assert.equal(leastAccess(undefined, ["orders:create:read"]).readOnly, false);
});

test("only a login for more than this address is called wide", async () => {
  provider();
  assert.equal((await discover(`${SERVER}?team=1`)).wide, false);
  provider({ about: { resource: "https://mcp.shop.example" } });
  assert.equal((await discover(SERVER)).wide, true);
});

test("a server that names no resource is not called wide", async () => {
  provider({ server: { issuer: "https://mcp.shop.example" }, about: { resource: undefined } });
  assert.equal((await discover(`${SERVER}?team=1`)).wide, false);
});

test("the code is taken only when the answer names its sender once", () => {
  const from = (query) => () => codeFrom(new URLSearchParams(query), { issuer: AUTH });
  assert.equal(from(`code=1&iss=${AUTH}`)(), "1");
  for (const query of ["code=1", "code=1&iss=https://evil.example", `code=1&iss=${AUTH}&iss=https://evil.example`]) assert.throws(from(query), /did not come from/);
});

test("a complete and safe sign-in is used", async () => {
  provider();
  assert.equal((await discover(SERVER)).host, "login.shop.example");
});

for (const [what, server] of [
  ["cannot prove who answers", { authorization_response_iss_parameter_supported: undefined }],
  ["names itself differently", { issuer: "https://other.example" }],
  ["has no PKCE", { code_challenge_methods_supported: ["plain"] }],
  ["opens a script", { authorization_endpoint: "javascript:alert(1)" }],
  ["takes the code without https", { token_endpoint: "http://login.shop.example/token" }],
  ["registers without https", { registration_endpoint: "http://login.shop.example/register" }],
]) test(`a sign-in server that ${what} is not used`, async () => {
  provider({ server });
  assert.equal(await discover(SERVER), null);
});

test("sign-in details for another address stop the sign-in", async () => {
  provider({ about: { resource: "https://mcp.victim.example/mcp" } });
  await assert.rejects(discover(SERVER), /different address/);
});
