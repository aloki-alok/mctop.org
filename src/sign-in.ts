import { type Fields, isFields, LIMITS, type Limiter, readCapped, refuse, refusedCaller, type Send, targetOf } from "./relay.ts";

const ANSWER_LIMIT = 256 * 1024;
const METADATA = /^(?:\/.*)?\/\.well-known\/(?:oauth-protected-resource|oauth-authorization-server|openid-configuration)(?:\/.*)?$/;
const CLIENT_AUTH = new Set(["none", "client_secret_post"]);
const RETURNED = {
  register: ["client_id", "client_secret"],
  token: ["access_token", "token_type"],
  refused: ["error", "error_description"],
} as const;

type Exchange = { init: RequestInit; keep?: readonly string[] };

const isText = (value: unknown): value is string => typeof value === "string" && value !== "";

function pick(fields: Fields, names: readonly string[]): Fields {
  return Object.fromEntries(names.filter((name) => isText(fields[name])).map((name) => [name, fields[name]]));
}

function parsed(text: string | null): Fields | null {
  try {
    const value: unknown = JSON.parse(text ?? "");
    return isFields(value) ? value : null;
  } catch (error) {
    if (error instanceof SyntaxError) return null;
    throw error;
  }
}

function registration({ auth }: Fields, back: string): Exchange | null {
  if (!isText(auth) || !CLIENT_AUTH.has(auth)) return null;
  const details = {
    client_name: "mctop",
    client_uri: "https://mctop.org",
    redirect_uris: [back],
    grant_types: ["authorization_code"],
    response_types: ["code"],
    token_endpoint_auth_method: auth,
  };
  return { init: { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(details) }, keep: RETURNED.register };
}

function codeExchange({ code, verifier, client, secret, resource }: Fields, back: string): Exchange | null {
  if (!isText(code) || !isText(verifier) || !isText(client)) return null;
  const form = new URLSearchParams({ grant_type: "authorization_code", code, code_verifier: verifier, client_id: client, redirect_uri: back });
  if (isText(secret)) form.set("client_secret", secret);
  if (isText(resource)) form.set("resource", resource);
  return { init: { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body: form.toString() }, keep: RETURNED.token };
}

function exchangeFor(asked: Fields, target: URL, back: string): Exchange | null {
  if (asked.step === "metadata") return METADATA.test(target.pathname) ? { init: { method: "GET" } } : null;
  if (asked.step === "register") return registration(asked, back);
  if (asked.step === "token") return codeExchange(asked, back);
  return null;
}

export async function signIn({ request, limiter, send }: { request: Request; limiter: Limiter; send: Send }): Promise<Response> {
  if (request.method !== "POST") return refuse(405, "method not allowed", { allow: "POST" });
  const refused = await refusedCaller(request, limiter);
  if (refused) return refused;

  const text = await readCapped(request, LIMITS.request);
  if (text === null) return refuse(413, "request too large");
  const asked = parsed(text);
  const target = asked && isText(asked.url) ? targetOf(asked.url) : null;
  const exchange = asked && target && exchangeFor(asked, target, `${new URL(request.url).origin}/score/signed-in/`);
  if (!exchange) return refuse(400, "not a sign-in step the relay forwards");

  const headers = { accept: "application/json", "user-agent": "mctop-relay (+https://mctop.org)", ...exchange.init.headers };
  try {
    const answer = await send(target.href, { ...exchange.init, headers, redirect: "manual", signal: AbortSignal.timeout(LIMITS.milliseconds) });
    if (answer.status >= 300 && answer.status < 400) {
      await answer.body?.cancel();
      return refuse(502, "the sign-in server redirected");
    }
    const fields = parsed(await readCapped(answer, ANSWER_LIMIT));
    if (!fields) return refuse(answer.ok ? 502 : answer.status, "the sign-in server did not answer with JSON");
    const keep = answer.ok ? exchange.keep : RETURNED.refused;
    return Response.json(keep ? pick(fields, keep) : fields, { status: answer.status, headers: { "cache-control": "no-store", "x-content-type-options": "nosniff" } });
  } catch (error) {
    if (error instanceof Error) return refuse(502, "the sign-in server did not answer");
    throw error;
  }
}
