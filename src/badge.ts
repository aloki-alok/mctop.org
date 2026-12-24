type Row = [score: number | null, tools: number | null];
type Assets = { fetch: (request: Request) => Promise<Response> };
type Face = { text: string; color: string };

const LABEL = "mctop";
const BLUE = "#1f34e0";
const GREY = "#5d5e66";
const CHAR = 7;
const PADDING = 14;

export function keyOf(address: string): string | null {
  if (!URL.canParse(address)) return null;
  const url = new URL(address);
  if (url.protocol !== "https:" && url.protocol !== "http:") return null;
  return `${url.host}${url.pathname}${url.search}`.replace(/\/+$/, "");
}

async function shardOf(key: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(key));
  return new Uint8Array(digest)[0].toString(16).padStart(2, "0");
}

function face(row: Row | undefined): Face {
  if (!row) return { text: "not scored", color: GREY };
  if (row[0] === null) return { text: "needs sign-in", color: GREY };
  return { text: `${row[0]}/100`, color: BLUE };
}

function draw({ text, color }: Face): string {
  const left = LABEL.length * CHAR + PADDING;
  const right = text.length * CHAR + PADDING;
  const word = (x: number, value: string) => `<text x="${x}" y="14">${value}</text>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${left + right}" height="20" role="img" aria-label="${LABEL}: ${text}"><title>${LABEL}: ${text}</title><rect width="${left}" height="20" fill="#111114"/><rect x="${left}" width="${right}" height="20" fill="${color}"/><g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11" text-anchor="middle">${word(left / 2, LABEL)}${word(left + right / 2, text)}</g></svg>`;
}

const refuse = (status: number, message: string) => new Response(message, { status, headers: { "cache-control": "no-store" } });

export async function badge(request: Request, assets: Assets): Promise<Response> {
  const key = keyOf(new URL(request.url).searchParams.get("url") ?? "");
  if (!key) return refuse(400, "Add ?url= with the address of an MCP server.");
  const shard = await assets.fetch(new Request(new URL(`/leaderboard/scores/${await shardOf(key)}.json`, request.url)));
  if (!shard.ok) return refuse(503, "The scores did not load. Try again.");
  const rows = new Map<string, Row>(Object.entries((await shard.json()) as Record<string, Row>));
  return new Response(draw(face(rows.get(key))), {
    headers: {
      "content-type": "image/svg+xml; charset=utf-8",
      "cache-control": "public, max-age=3600",
      "access-control-allow-origin": "*",
      "x-content-type-options": "nosniff",
    },
  });
}
