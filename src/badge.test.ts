import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { badge, keyOf } from "./badge.ts";

const SCORES: Record<string, [number | null, number | null]> = {
  "mcp.context7.com/mcp": [97, 2],
  "mcp.notion.com/mcp": [null, null],
};
const reads: string[] = [];
const assets = {
  fetch: async (request: Request) => {
    reads.push(new URL(request.url).pathname);
    return Response.json(SCORES);
  },
};
const get = (query: string) => badge(new Request(`https://mctop.org/badge.svg${query}`), assets);
const ask = (address: string) => get(`?url=${encodeURIComponent(address)}`);

test("a scored server shows its score", async () => {
  const reply = await ask("https://mcp.context7.com/mcp");
  assert.equal(reply.status, 200);
  assert.equal(reply.headers.get("content-type"), "image/svg+xml; charset=utf-8");
  assert.match(await reply.text(), /mctop: 97\/100/);
});

test("the same server is found with a final slash or a capital in the host", async () => {
  assert.match(await (await ask("https://MCP.Context7.com/mcp/")).text(), /97\/100/);
});

test("the score is read from the shard the build wrote for that address", async () => {
  reads.length = 0;
  await ask("https://mcp.context7.com/mcp");
  assert.deepEqual(reads, ["/leaderboard/scores/5f.json"]);
});

test("a server behind a login never shows a number", async () => {
  assert.match(await (await ask("https://mcp.notion.com/mcp")).text(), /mctop: needs sign-in/);
});

test("an unknown server says not scored, and its address is not printed", async () => {
  const text = await (await ask("https://x.example/<script>")).text();
  assert.match(text, /mctop: not scored/);
  assert.doesNotMatch(text, /script|example/);
});

test("a name from the object prototype is not a score", async () => {
  assert.match(await (await ask("https://constructor")).text(), /not scored/);
});

test("a missing or broken address is refused", async () => {
  assert.equal((await get("")).status, 400);
  assert.equal((await ask("not an address")).status, 400);
});

test("a failed score read is not cached as an answer", async () => {
  const down = { fetch: async () => new Response("", { status: 500 }) };
  const reply = await badge(new Request("https://mctop.org/badge.svg?url=https%3A%2F%2Fa.com"), down);
  assert.equal(reply.status, 503);
  assert.equal(reply.headers.get("cache-control"), "no-store");
});

test("a server has the same name here and in the build", () => {
  const keys: [string, string][] = JSON.parse(readFileSync(new URL("../data/tests/keys.json", import.meta.url), "utf8"));
  for (const [address, key] of keys) assert.equal(keyOf(address), key);
});
