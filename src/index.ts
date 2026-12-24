import { badge } from "./badge.ts";
import { type Limiter, relay } from "./relay.ts";
import { signIn } from "./sign-in.ts";

interface Env {
  ASSETS: { fetch: (req: Request) => Promise<Response> };
  RELAY_LIMIT: Limiter;
}

export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    const url = new URL(req.url);
    if (url.hostname.startsWith("www.")) {
      url.hostname = url.hostname.slice(4);
      return Response.redirect(url.toString(), 308);
    }
    if (url.pathname === "/badge.svg") return badge(req, env.ASSETS);
    const serve = url.pathname === "/relay" ? relay : url.pathname === "/relay/sign-in" ? signIn : null;
    if (serve) return serve({ request: req, limiter: env.RELAY_LIMIT, send: (target, init) => fetch(target, init) });
    return env.ASSETS.fetch(req);
  },
};
