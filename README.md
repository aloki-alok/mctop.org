# mctop.org

The website for [mctop](https://github.com/aloki-alok/mctop): home, docs, leaderboard and 404, built as static files into `public/` and served by a Cloudflare Worker. Every push to `main` deploys, and a nightly run picks up new releases and leaderboard results.

## Build and preview

1. Write the releases feed: `gh api repos/aloki-alok/mctop/releases --jq '.[0:6][] | "\(.tag_name)|\(.published_at[:10])|\(.name)"' > releases.txt`
2. Copy the agent results: `mkdir -p leaderboard && cp ../mctop/leaderboard/results/*.json leaderboard/`
3. Build: `python3 build.py`
4. Preview with the real redirects and headers: `npx wrangler dev --port 8788`

Safari and WebKit stall on `wrangler dev`, because the security policy upgrades requests to https. To check them, serve `public/` with `python3 -m http.server`.

## Check a change

- `uv run --with playwright python -I checks/pages.py http://127.0.0.1:8788 /tmp/shot / /docs/ /leaderboard/ /404.html` takes desktop and phone screenshots, and prints sideways scroll and page errors.
- `uv run --with playwright python -I checks/explore.py http://127.0.0.1:8788/docs/ /tmp/xp` clicks and keys through the Explore demo on the docs page.

## Where things live

| Path | Holds |
|---|---|
| `build.py` | Every page, plus `llms.txt`, `robots.txt`, `sitemap.xml`, `_headers` and `_redirects` |
| `builder/` | Page parts: head, nav and footer (`shell.py`), docs, leaderboard, lint table, home body |
| `data/runs/` | Real mctop output shown on the docs page |
| `data/servers/` | Lint and client results for the public servers. Rerun with `python3 data/servers/collect.py` |
| `public/assets/` | Stylesheets and scripts, written by hand |
| `public/img/` | Riso pictures, each in a full and an 800-wide version |

`builder/share_images.py` renders the link preview images in `public/brand/`. `builder/wordmark.py builder` redraws the dot wordmark.

## Design rules

- Cool grey paper (#eceef1, #f7f8fa), cobalt ink (#1d3f7c) and one orange accent (#df6a22). Orange text is #a8470f. Code sits on one night surface (#0f1a33).
- Host Grotesk for the home page, Instrument Sans for docs and leaderboard text, Instrument Serif for docs and leaderboard headlines, JetBrains Mono for code, labels, and numbers.
- Numbers on the site come from real runs saved in `data/`. No "recorded on" footnotes.
- No inline `style=` attributes and no inline scripts: the security policy blocks them.
