# Deployment Guide

Tested versions: Python 3.13, Node 22. Python 3.10+ and Node 22+ are expected to work.
A first Vercel backend deployment failed on a read-only SQLite path; section 5A is the fix, but the fixed version has
**not** been redeployed or tested on Vercel by the author of this guide. Treat the steps below as a checklist and
report problems.

## 1. Run locally
**Backend** (terminal 1)
```
cd backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                 # Windows: copy .env.example .env
python -m pytest
uvicorn app.asgi:app --reload        # http://localhost:8000/docs
```
**Frontend** (terminal 2, from the project root)
```
npm install
cp .env.example .env                 # VITE_API_URL=http://localhost:8000
npm test
npm run dev                          # http://localhost:5173
```

## 2. How frontend and backend connect
- The frontend calls the address in `VITE_API_URL` (set at **build time**; rebuild after changing it).
- The backend only accepts browser calls from the origins in `CORS_ORIGINS` (exact origins, no `*`).
  Local default: `http://localhost:5173,http://127.0.0.1:5173`.
- In **Settings**, "Test connection" shows whether the browser can reach the API.

## 3. Environment variables
**Backend (`backend/.env` or host settings)**
| Variable | Default | Notes |
|---|---|---|
| `CYBERGUARD_ENV` | `development` | Use `production` when deployed (turns docs off, adds HSTS, requires https CORS origins) |
| `CORS_ORIGINS` | localhost:5173 | Your frontend URL(s), e.g. `https://cyberguard.example`. **Required when `CYBERGUARD_ENV=production`** (the app refuses to start without it) |
| `DATABASE_PATH` | `backend/data/cyberguard.db` (on Vercel, if unset: `/tmp/cyberguard.db`) | Must be a writable file path; the parent folder is created automatically. Use persistent storage if you want history to survive restarts. On Vercel only `/tmp` is writable and it is **temporary** |
| `RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS` | 60 / 60 | Per IP |
| `MAX_BODY_BYTES` | 16384 | |
| `MAX_CLIENTS` | 10000 | Cap on anonymous clients |
| `DOCS_ENABLED` | true in dev, false in production | |
| `LOG_LEVEL` | INFO | |

**Frontend (`.env`)**: `VITE_API_URL` only. Never put secrets in frontend variables: they are public in the built files.
This project needs no secrets today. Never commit `.env` (it is in `.gitignore`).

## 4. Deploy the frontend (static site)
Any static host works: Netlify, Vercel, Cloudflare Pages, GitHub Pages.
- Build command: `npm run build`   ·   Publish folder: `dist`
- Set `VITE_API_URL` to your deployed API address (https) in the host's build settings.
- Routing uses `/#/...` URLs, so no redirect rules are needed.
- **Security headers:** `public/_headers` is read by **Netlify only** (replace `YOUR-BACKEND-URL` in it first). **Vercel
  ignores that file and uses `vercel.json`** (see section 5A). On Cloudflare, set the same headers in their
  configuration. GitHub Pages cannot set headers (a known limitation).
- Always serve over HTTPS (the browser's hashing feature requires a secure page).

## 5. Deploy the backend
Needs a host that runs a Python process (Render, Railway, Fly.io, a VPS). Settings:
- Install: `pip install -r requirements.txt`   ·   Root directory: `backend`
- Start: `uvicorn app.asgi:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"`
- Set `CYBERGUARD_ENV=production` and `CORS_ORIGINS=https://<your-frontend>`.
- `--proxy-headers` makes the rate limiter see the real client IP behind the host's proxy.
  Use `--forwarded-allow-ips="*"` **only** if the app is reachable solely through the host's proxy; otherwise
  set it to the proxy's address, or clients could fake their IP and dodge the limit.
- Run **one** worker process (the rate limiter and SQLite writes are per process).

### Hosting limitations (read before choosing a free plan)
- **SQLite needs a persistent disk.** Many free plans (and Vercel's `/tmp`) have an ephemeral file system: data is lost
  on restart or deploy. Use a plan with a persistent volume (set `DATABASE_PATH` to it), or accept that server history
  is temporary.
- **Free instances sleep.** The first request after idle time can take 30-60 seconds. The frontend will show
  "backend not reachable" or wait; the browser-only tools keep working.
- **Free plans may limit CPU, memory, bandwidth or monthly hours.**
- The in-memory rate limiter resets on every restart.
- No backups are made for you. Copy the SQLite file regularly if the data matters.
- Static hosts that cannot set headers (GitHub Pages) will not apply `public/_headers` or `vercel.json`.

## 5A. Vercel (frontend and backend as two projects)
This is the setup used for the first deployment: the frontend and the backend are separate Vercel projects.
Nothing here is deployed automatically; you do it yourself and then run the checklist in section 6.

**Backend project** (root directory `backend`). Environment variables:
| Variable | Value |
|---|---|
| `CYBERGUARD_ENV` | `production` |
| `CORS_ORIGINS` | the exact origin of your **frontend** Vercel project, e.g. `https://<your-frontend>.vercel.app` (https, no path, no `*`) |
| `DATABASE_PATH` | `/tmp/cyberguard.db` |
| `DOCS_ENABLED` | optional; leave unset to keep `/docs` off in production |

- Why `/tmp`: the Vercel code folder is read-only, so the default `backend/data/cyberguard.db` fails with a read-only
  error at start-up (this is what happened on the first deploy). Only `/tmp` is writable. If `DATABASE_PATH` is unset
  and Vercel's `VERCEL` variable is present, the app falls back to `/tmp/cyberguard.db`; set it explicitly anyway.
- **`/tmp` is not persistent.** Server history can disappear at any time: when an instance is recycled, on cold starts,
  and on every redeploy. Different instances may also have different files. Server history is optional and off by
  default, and the browser-only tools and local history do not depend on it. Do not tell users the server copy is durable.
  For durable history you would need a persistent database (not included; this project uses no paid services).
- If the database still cannot be opened, the app stops at start-up with a message that names `DATABASE_PATH`
  and `/tmp/cyberguard.db`; read it in the Vercel function logs.
- The rate limiter is in memory per instance, so on serverless it is only a rough brake, and the client IP it sees
  depends on Vercel's proxy headers. **Not verified on Vercel.** Treat abuse protection as limited.
- Vercel must find the ASGI `app` object. `backend/app/asgi.py` exposes `app`. I could not verify Vercel's
  entry-point detection from here; your first deploy reached the database step, so an entry point was found.

**Frontend project** (root directory: the project root; framework preset Vite; build `npm run build`; output `dist`):
| Variable | Value |
|---|---|
| `VITE_API_URL` | `https://backend-delta-umber-34.vercel.app` (public value, read at **build** time: redeploy after changing it) |

- `vercel.json` (project root) sets `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`
  and a `Content-Security-Policy` for every path. Its `connect-src` allows only `'self'` and
  `https://backend-delta-umber-34.vercel.app`. **If the backend's Vercel domain changes, update that origin in
  `vercel.json` (and `VITE_API_URL`), then redeploy**, or the browser will block every API call.
- The policy allows scripts only from the site itself, inline styles (the progress bar uses one), `data:` images and
  nothing else. It was checked in headless Chromium against a bundle of the app with zero violations, but **not**
  against the real Vite production build or on Vercel itself. After deploying, open the browser console on each page.
- Hash routing (`/#/...`) means no rewrite rules are needed.

## 6. Test the deployed application
Replace `API` and `WEB` with your real HTTPS addresses.
```
# 1. API is up
curl -s https://API/api/v1/health
# expected: {"status":"ok","version":"0.2.0"}

# 2. URL analysis works and is classified
curl -s -X POST https://API/api/v1/url/analyze -H "Content-Type: application/json" \
     -d '{"url":"http://192.168.1.1/login"}'
# expected: "risk":"High" with reasons and checks

# 3. Bad input is rejected clearly
curl -s -X POST https://API/api/v1/url/analyze -H "Content-Type: application/json" -d '{"url":"javascript:alert(1)"}'
# expected: HTTP 422 with a plain message

# 4. Security headers present
curl -sI https://API/api/v1/health | grep -iE "strict-transport|x-content-type|x-frame|content-security"

# 5. API docs hidden in production
curl -s -o /dev/null -w "%{http_code}\n" https://API/docs          # expected: 404

# 6. CORS allows only your frontend
curl -si -X OPTIONS https://API/api/v1/health -H "Origin: WEB" -H "Access-Control-Request-Method: GET" | grep -i access-control
curl -si -X OPTIONS https://API/api/v1/health -H "Origin: https://evil.example" -H "Access-Control-Request-Method: GET" | grep -i access-control
# expected: first shows allow-origin = WEB, second shows nothing

# 7. Protected routes need a token
curl -s -o /dev/null -w "%{http_code}\n" https://API/api/v1/dashboard   # expected: 401

# 8. Rate limit (should end with 429)
for i in $(seq 1 70); do curl -s -o /dev/null -w "%{http_code} " -X POST https://API/api/v1/url/analyze \
  -H "Content-Type: application/json" -d '{"url":"https://example.com"}'; done
```
Then in the browser: open `WEB`, run the URL checker, hash a file, open Settings and press **Test connection**, turn on
server history, do a check, and confirm it appears (ask the host for a shell or read the DB) and that
**Delete all my data** removes it. Run the checklist again after every deploy.

## 7. Before going public
- [ ] Run `python -m pytest` (including `tests/test_api.py`, which is skipped when FastAPI/httpx are missing) and `npm test`, and fix any failure.
- [ ] Run `npm install` then `npm run build`, open the result, and check every page.
- [ ] Run `npm audit` and `pip-audit`, commit `package-lock.json`.
- [ ] Confirm no `.env`, `*.db` or secrets are in the repository (`git status`, `git log -p | grep -i secret`).
- [ ] Add your own screenshots to `docs/screenshots/` and a LICENSE file of your choice.
