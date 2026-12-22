import { type Limiter, relay } from "./relay.ts";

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
    if (url.pathname === "/relay") {
      return relay({ request: req, limiter: env.RELAY_LIMIT, send: (target, init) => fetch(target, init) });
    }
    return env.ASSETS.fetch(req);
  },
};
