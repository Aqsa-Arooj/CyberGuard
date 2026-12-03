# CyberGuard Architecture

## Overview
CyberGuard is a single-page web app (React) with an optional Python API (FastAPI + SQLite).
It is **local-first**: every tool works in the browser, and the server is used only where it is
needed (URL analysis) or where the user opts in (history copy).

```
┌──────────────────────────── Browser ─────────────────────────────┐
│ React app (Vite)                                                  │
│  pages/  → UI for each feature                                    │
│  lib/    → passwordAnalyzer, sha256 (Web Crypto), report, storage │
│  data/   → lessons, quizzes, threats, phishing content            │
│  localStorage: history, progress, scores  (+ token if opted in)   │
└──────────────┬──────────────────────────────────┬─────────────────┘
               │ URL text (always, for analysis)  │ file hashes, scores, progress
               │                                  │ (only if "server history" is ON)
               ▼                                  ▼
┌────────────────────────────── FastAPI ───────────────────────────┐
│ CORS → BodyLimit → Security (rate limit, headers, safe log) →     │
│ routers → services/url_analyzer (text only) → repository → SQLite │
└───────────────────────────────────────────────────────────────────┘
```

## What runs where (privacy matrix)
| Data | Browser | Server |
|---|---|---|
| Password typed in the checker | Analyzed in memory only | Never sent, no field exists for it |
| Password score and label | Saved locally | Only if server history is ON |
| File contents | Read to compute SHA-256, then dropped | Never sent |
| File name, size, SHA-256 | Saved locally | Only if server history is ON |
| URL text | Kept (without query/username) | Always sent for analysis; saved only if server history is ON (without query/username) |
| Quiz scores, lesson progress | Saved locally | Only if server history is ON |
| Anonymous token | localStorage (only if ON) | SHA-256 hash of it only |

## Frontend (`src/`)
- `App.jsx`: layout, sidebar, routes (HashRouter, so static hosting needs no rewrite rules).
- `pages/`: one file per page (Home, Dashboard, Reports, PhishingLab, UrlChecker, PasswordCheck,
  FileIntegrity, Academy, Lesson, Quiz, ThreatLibrary, Progress, Settings, NotFound).
- `lib/storage.js`: the only code that reads or writes localStorage. It validates loaded data so
  damaged data cannot crash the app, caps lists at 100 entries, and triggers the optional server copy.
- `lib/sync.js`, `lib/token.js`, `api/client.js`: optional server copy, token handling, HTTP client.
- `lib/report.js`: builds the Security Report from saved activity (pure function, unit-tested).
- `components/ErrorBoundary.jsx`: shows a message instead of a blank page if a page crashes.

## Backend (`backend/app/`)
| Module | Responsibility |
|---|---|
| `main.py` | App factory: middleware order, CORS, error handlers, routers |
| `asgi.py` | Server entry point (`uvicorn app.asgi:app`) |
| `config.py` | Reads environment variables, refuses unsafe values (`*` CORS, http origins in production) |
| `security.py` | Body-size limit (also for chunked uploads), rate limit, security headers, log sanitising |
| `ratelimit.py` | In-memory sliding-window limiter |
| `tokens.py` | Token format rules and hashing |
| `deps.py` | Per-request DB connection and client identity |
| `schemas.py` | Request/response models (unknown fields refused, size limits) |
| `repository.py` | All SQL (parameterized), history caps, deletion |
| `database.py` | SQLite schema with CHECK constraints and foreign keys |
| `services/url_analyzer.py` | The 15 text-only URL checks and risk scoring |
| `routers/` | Thin HTTP layer: `health.py`, `urls.py`, `history.py` |

### Request path
1. **CORS** (outermost, so error responses still carry CORS headers)
2. **BodyLimit**: reads at most `MAX_BODY_BYTES`; rejects larger bodies with 413
3. **Security**: per-IP rate limit (429), security headers, access log (method, path, status only)
4. **Router → dependency → repository → SQLite**
5. **Error handlers**: validation errors become one readable 422 message; unexpected errors become a generic 500

### Database (SQLite)
`clients` (token hash only) → `url_checks`, `file_checks`, `password_checks`, `quiz_results`,
`lesson_progress`, `activity`. All child tables use `ON DELETE CASCADE`, so deleting a client removes
everything. No table has a column for passwords or file content (a test checks this).

## Key design decisions
1. **No accounts.** Fewer secrets and less personal data to protect. Trade-off: no recovery, no multi-device.
2. **Hash and password analysis in the browser.** Sensitive input never leaves the device.
3. **Server history is opt-in.** The default is no server storage.
4. **The URL analyzer never opens links.** No SSRF surface, no malware exposure. Trade-off: heuristics only.
5. **Server owns quiz titles/totals and lesson IDs.** A client cannot invent records (a test keeps them in sync with `src/data`).
6. **Thin routes, plain-Python core.** The analyzer, repository, config and limiter can be tested without a web server.

## API contract (summary)
Base path `/api/v1`. Full interactive docs at `/docs` (development).
`GET /health` · `POST /url/analyze` · `GET /url/history` · `POST|GET /files/checks` ·
`POST|GET /password-checks` · `POST|GET /quiz/results` · `GET /progress` ·
`PUT /progress/lessons/{id}` · `GET /dashboard` · `DELETE /data`.
Routes other than `health` and `url/analyze` require the `X-Client-Token` header.
