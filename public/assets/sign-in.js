const CHANNEL = "mctop-sign-in";
const PATIENCE_MS = 5 * 60 * 1000;
const HELLO = { jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-11-25", capabilities: {}, clientInfo: { name: "mctop", version: "web" } } };

export class SignInError extends Error {}

const back = () => `${location.origin}/score/signed-in/`;
const isHttps = (address) => URL.canParse(address) && new URL(address).protocol === "https:";
const sameIssuer = (a, b) => String(a).replace(/\/$/, "") === String(b).replace(/\/$/, "");
const folder = (path) => (path.endsWith("/") ? path : `${path}/`);

export function covers(resource, server) {
  if (!URL.canParse(resource)) return false;
  const [above, below] = [new URL(resource), new URL(server)];
  if (above.origin !== below.origin || above.search || above.hash || above.username || above.password) return false;
  return above.pathname.length <= below.pathname.length && folder(below.pathname).startsWith(folder(above.pathname));
}

const parts = (scope) => scope.toLowerCase().split(/[^a-z]+/);
const CHANGES = ["write", "admin", "delete", "manage", "send", "create", "update", "edit", "modify", "execute"];
const onlyReads = (scope) => parts(scope).some((part) => part === "read" || part === "readonly") && !parts(scope).some((part) => CHANGES.includes(part));

export function leastAccess(challenge, offered) {
  const words = (text) => String(text).split(/\s+/).filter(Boolean);
  const asked = words(challenge ?? "");
  const all = asked.length ? asked : [...new Set((offered ?? []).flatMap(words))];
  const reading = all.filter(onlyReads);
  if (reading.length) return { scopes: reading, readOnly: true };
  return { scopes: asked.length || all.length <= 3 ? all : [], readOnly: false };
}

async function viaRelay(step) {
  const answer = await fetch("/relay/sign-in", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(step) });
  if (answer.status === 429) throw new SignInError("That was many requests in a short time. Wait a minute, then try again.");
  const fields = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new SignInError(fields.error_description || fields.error || "The sign-in server did not give a usable answer.");
  return fields;
}

const metadata = (url) => viaRelay({ step: "metadata", url }).catch((reason) => {
  if (reason instanceof SignInError && !/many requests/.test(reason.message)) return null;
  throw reason;
});

async function firstOf(addresses, fits) {
  for (const address of addresses) {
    const found = isHttps(address) && await metadata(address);
    if (found && fits(found)) return found;
  }
  return null;
}

const readChallenge = (text) => ({ metadata: /resource_metadata="?([^",\s]+)/i.exec(text)?.[1], scope: /(?:^|[\s,])scope="([^"]*)"/i.exec(text)?.[1] });

async function challengeOf(url) {
  const answer = await fetch("/relay", { method: "POST", headers: { "content-type": "application/json", accept: "application/json, text/event-stream", "x-mctop-target": url }, body: JSON.stringify(HELLO) });
  const text = answer.headers.get("x-mctop-challenge") ?? "";
  await answer.body?.cancel();
  return readChallenge(text);
}

function issuerAddresses(issuer) {
  const { origin, pathname } = new URL(issuer);
  const path = pathname.replace(/\/$/, "");
  return [...new Set([`${origin}/.well-known/oauth-authorization-server${path}`, `${origin}/.well-known/openid-configuration${path}`, `${origin}${path}/.well-known/openid-configuration`])];
}

export async function discover(url, known) {
  const { origin, pathname } = new URL(url);
  const path = pathname.replace(/\/$/, "");
  const challenge = known ? readChallenge(known) : await challengeOf(url);
  const about = await firstOf([...new Set([challenge.metadata, `${origin}/.well-known/oauth-protected-resource${path}`, `${origin}/.well-known/oauth-protected-resource`].filter(Boolean))], (found) => typeof found.resource === "string");
  if (about && !covers(about.resource, url)) throw new SignInError("This server's sign-in details name a different address, so we stopped before asking you to sign in.");
  const issuer = about ? about.authorization_servers?.[0] : origin;
  if (!isHttps(issuer)) return null;
  const server = await firstOf(issuerAddresses(issuer), (found) => sameIssuer(found.issuer, issuer));
  if (!server || !server.registration_endpoint || !server.code_challenge_methods_supported?.includes("S256")) return null;
  if (server.authorization_response_iss_parameter_supported !== true) return null;
  if (![server.authorization_endpoint, server.token_endpoint, server.registration_endpoint].every(isHttps)) return null;
  const ways = server.token_endpoint_auth_methods_supported ?? ["none"];
  const auth = ["none", "client_secret_post"].find((way) => ways.includes(way));
  if (!auth) return null;
  const resource = about?.resource ?? url;
  return { server, auth, resource, wide: Boolean(about) && !covers(`${origin}${path}`, resource), ...leastAccess(challenge.scope, about?.scopes_supported), host: new URL(server.authorization_endpoint).hostname };
}

const base64 = (bytes) => btoa(String.fromCharCode(...bytes)).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
const random = () => base64(crypto.getRandomValues(new Uint8Array(32)));

function answerFor(state, signal) {
  return new Promise((done, fail) => {
    const channel = new BroadcastChannel(CHANNEL);
    const timer = setTimeout(() => stop(new SignInError("The sign-in took longer than 5 minutes. Try again.")), PATIENCE_MS);
    const stop = (reason, found) => {
      clearTimeout(timer);
      channel.close();
      signal.removeEventListener("abort", cancel);
      if (reason) fail(reason);
      else done(found);
    };
    const cancel = () => stop(signal.reason);
    signal.addEventListener("abort", cancel);
    channel.onmessage = ({ data }) => {
      const found = new URLSearchParams(String(data));
      if (found.get("state") === state) stop(null, found);
    };
  });
}

export function codeFrom(found, server) {
  const issuers = found.getAll("iss");
  if (issuers.length !== 1 || !sameIssuer(issuers[0], server.issuer)) throw new SignInError("The answer did not come from the sign-in server we asked, so we ignored it.");
  if (found.get("error")) throw new SignInError(found.get("error") === "access_denied" ? "You did not approve the sign-in." : found.get("error_description") || `The sign-in failed: ${found.get("error")}.`);
  if (!found.get("code")) throw new SignInError("The sign-in server did not send a code back.");
  return found.get("code");
}

async function exchange({ server, resource }, { client, secret, code, verifier }) {
  const step = { step: "token", url: server.token_endpoint, client, secret, code, verifier, resource };
  const form = new URLSearchParams({ grant_type: "authorization_code", code, code_verifier: verifier, client_id: client, redirect_uri: back(), resource });
  if (secret) form.set("client_secret", secret);
  let answer;
  try {
    answer = await fetch(server.token_endpoint, { method: "POST", body: form, headers: { accept: "application/json", "mcp-protocol-version": "2025-11-25" }, credentials: "omit", redirect: "error" });
  } catch {
    return viaRelay(step);
  }
  const fields = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new SignInError(fields.error_description || fields.error || "The sign-in server refused the code.");
  return fields;
}

export async function signIn(plan, { open, signal }) {
  const { server, auth, resource, scopes } = plan;
  const { client_id: client, client_secret: secret } = await viaRelay({ step: "register", url: server.registration_endpoint, auth });
  signal.throwIfAborted();
  if (!client) throw new SignInError("The sign-in server did not register mctop.");
  const [state, verifier] = [random(), random()];
  const proof = base64(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier))));
  const page = new URL(server.authorization_endpoint);
  const asked = { response_type: "code", client_id: client, redirect_uri: back(), state, code_challenge: proof, code_challenge_method: "S256", resource, ...(scopes.length > 0 && { scope: scopes.join(" ") }) };
  for (const [name, value] of Object.entries(asked)) page.searchParams.set(name, value);
  const answer = answerFor(state, signal);
  open(page.href);
  const code = codeFrom(await answer, server);
  const { access_token: token } = await exchange(plan, { client, secret, code, verifier });
  signal.throwIfAborted();
  if (!token) throw new SignInError("The sign-in server did not send a login back.");
  return token;
}
