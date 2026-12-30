# Matrix Offline Screen

🎯 **TL;DR** — A single-file Matrix-rain "deployment underway" screen for when your site is down for a rebuild, plus a dry-run-first script that flips Cloudflare Worker routes between your staging screen and your live site. No build step, no dependencies, no hardcoded accounts: copy one config file, edit your lines and links, serve it anywhere static.

## 🧭 What it does · 2 pieces, 0 dependencies
- **`index.html`** — terminal card over falling glyph rain: shuffled typewriter lines, a status log, a progress bar, and link pills. Everything visible (title, message, lines, status, links) comes from `config.json`; without one, generic defaults render.
- **`site-toggle.py`** — points your hostnames at the staging Worker or the live Worker by rewriting only the exact `<hostname>/*` routes. Dry-run by default; `--apply` executes.

## 🏗️ Architecture

One static file and one stdlib script: visitors hit whichever Worker the hostname routes point at, and `site-toggle.py` rewrites those routes through the Cloudflare API.

```mermaid
flowchart LR
  V[Visitor] --> R{Cloudflare<br/>Worker route}
  R -->|staging| S[website-staging Worker<br/>serves index.html]
  R -->|live| L[website Worker<br/>your real site]
  S -->|"fetch, defaults if absent"| C[config.json<br/>lines · links · status]
  T[site-toggle.py<br/>dry-run default] -->|"--apply: GET · DELETE · POST<br/>/zones/…/workers/routes"| R
  E[Environment<br/>token · zone · hostnames] --> T
```

## 🚀 Usage · 3 steps to the screen

```bash
# 1. Your words, your links (placeholders ship in the example)
cp config.example.json config.json   # edit lines + socials; gitignored

# 2. Preview locally
python3 -m http.server 8000          # open http://localhost:8000

# 3. Ship index.html (+ config.json) from any static host or Worker
```

## 🔀 Usage · flip staging ⇄ live

```bash
cp .env.example .env                 # fill in your own values, never commit
set -a; source .env; set +a

python3 site-toggle.py staging       # dry-run: prints delete/add plan
python3 site-toggle.py staging --apply
python3 site-toggle.py live --apply  # back to the real site
```

Environment: `CLOUDFLARE_API_TOKEN` (Workers Routes edit on the zone) · `CLOUDFLARE_ZONE_ID` · `CLOUDFLARE_ACCOUNT_ID` (optional context) · `MATRIX_HOSTNAMES` (comma-separated) · `MATRIX_STAGING_SCRIPT` / `MATRIX_LIVE_SCRIPT` (Worker names).

## 🛡️ Safety model · dry-run first, exact-match only
- **Dry-run is the default.** Nothing changes until you pass `--apply`, and the plan prints before it executes.
- **Exact patterns only.** The toggle deletes/recreates routes matching `<hostname>/*` for hostnames you configured — every other route in the zone is untouched.
- **No secrets in the repo.** Token, zone, account, and hostnames come from the environment; `.env` and `config.json` are gitignored, and the token is never printed.
- **Links are validated.** Config socials render only for `http(s)` URLs, via `textContent` — config text cannot inject markup.
- **Reduced motion respected.** `prefers-reduced-motion` disables the rain and the typewriter.

## 🧪 Tests · no network, no credentials

```bash
python3 tests/test_site_toggle.py
python3 -m py_compile site-toggle.py
```

## 📄 License

Apache-2.0 — see `LICENSE`.
