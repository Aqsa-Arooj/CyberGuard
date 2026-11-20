# CyberGuard - Project Status

**Stages 1-4 complete in code.** Still needed from you: run the full tests and the real build on your computer (see Known issues).
**Updated:** 2026-11-20

## Completed
- **Frontend (React/Vite, Liquid Glass):** 12 pages: Home, Dashboard, Reports, Phishing Lab, URL Checker, Password Check, File Integrity, Academy (11 lessons), Quiz (2 sets), Threat Library, My Progress, Settings. Mobile menu, print styles.
- **Tools:** password checker and SHA-256 file checker run in the browser only; URL checker uses the backend (text-only analysis, 14 checks, Low/Medium/High).
- **Security Reports:** built from real saved activity; Markdown/JSON download and print.
- **Backend (FastAPI + SQLite):** URL analysis, history, dashboard, delete-my-data; strict validation; CORS allow-list; rate limit; body limit (incl. chunked); security headers; HSTS in production; safe logging; hashed anonymous token (no accounts).
- **Connection:** frontend calls the API; optional "server history" (off by default) copies results to SQLite; deleting data removes both copies.
- **Stage 4 review fixes:** chunked-upload size bypass, log forging via URL path, toy tokens (`aaaa...`) accepted, missing HSTS, secrets (query/username) kept in stored URLs, corrupted browser storage crashing pages, re-selected changed file not re-hashed, no error boundary, external Google Fonts removed.
- **Docs:** README, `docs/ARCHITECTURE.md`, `docs/THREAT_MODEL.md`, `docs/DEPLOYMENT.md`, `docs/CV_DESCRIPTION.md`.

## Test results (run in the build sandbox)
- Backend `pytest`: **141 passed, 1 skipped** (endpoint tests need FastAPI + httpx).
- Frontend `npm test`: **28 passed.**
- Browser (Chromium): 50 + 31 + 14 checks passed (all pages, tools, reports, sync, delete, bad storage, mobile).
- `ruff` bug/security rules: clean. Secrets scan: none found.

## Remaining tasks
1. Run `backend/tests/test_api.py`, `npm run build`, and look at every page (you).
2. Run `npm audit` and `pip-audit`; commit `package-lock.json`.
3. Add screenshots (`docs/screenshots/`) and a LICENSE.
4. Deploy using `docs/DEPLOYMENT.md` and run its test checklist.
5. Optional: reputation API, expiry of old anonymous data, shared rate-limit store, accessibility audit, CI.

## Folder structure
```
CyberGuard-main/
├── src/  api/ components/ data/ lib/ pages/ main.jsx App.jsx style.css
├── public/_headers
├── backend/  app/{main,asgi,config,security,ratelimit,tokens,deps,schemas,repository,database,constants}.py
│             app/services/url_analyzer.py  app/routers/{health,urls,history}.py  tests/
├── docs/  ARCHITECTURE.md THREAT_MODEL.md DEPLOYMENT.md CV_DESCRIPTION.md screenshots/
└── README.md PROJECT_STATUS.md package.json vite.config.js .env.example .gitignore
```

## Technologies
React 18, Vite 6, React Router 6, Lucide; Python, FastAPI, Pydantic v2, SQLite, Uvicorn; pytest, Node test runner, ruff.

## Known issues / limitations
- **Not yet run for real:** FastAPI HTTP layer (endpoint tests written, skipped here) and the Vite production build. Browser tests used a stand-in router, stand-in icons and a stand-in HTTP server that uses the real analyzer/schemas/SQLite. Expect small fixes.
- Icon names `FileText` and `Info` (Lucide) not checked against the installed package.
- Dependencies not scanned; no lockfile.
- Tested only in Chromium, 390 px emulation; not on real phones, not with screen readers.
- Error boundary exists but was not exercised in a browser test.
- URL analysis is heuristic (Low is not "safe"); server sees analyzed URLs.
- Token is a bearer secret in localStorage; rate limiter is in-memory; SQLite needs persistent storage when deployed.
- Full list: `docs/THREAT_MODEL.md` section 4.
