# CyberGuard
**Live demo (frontend):** https://cyber-guard-sand-two.vercel.app/
**Backend API:

A web-based defensive cybersecurity toolkit for students and beginners. It combines practical tools
(URL safety, password strength, file integrity), a phishing awareness lab, beginner lessons, quizzes,
a progress dashboard and downloadable security reports. It is built as a learning project, with privacy
and secure coding as design goals.

> **Status:** frontend and backend are complete and tested in a development sandbox. The FastAPI HTTP layer and the
> production Vite build have not been run yet. See [Testing](#testing) and [Security limitations](#security-limitations).

## Features
| Feature | How it works |
|---|---|
| **URL Safety Checker** | 14 text-only checks (HTTPS, IP/disguised IP, `user@host` trick, look-alike/punycode characters, shorteners, subdomain stacking, brand impersonation incl. `paypa1` swaps, suspicious words, risky endings, port, hyphens, URL shape, embedded redirect). Returns Low/Medium/High with reasons and every check. **The link is never opened.** |
| **Password Strength Checker** | Runs only in the browser: length, character types, common passwords (incl. `p@ssw0rd`), sequences, repeats, entropy estimate, tips. The password is never sent or stored. |
| **File Integrity Checker** | SHA-256 in the browser (Web Crypto). Compare a file with a saved hash, or two hashes. Files are never uploaded or run. |
| **Phishing Lab** | 5 topics, warning signs, tips, 3 annotated examples (made-up `.example` addresses) and a quiz. |
| **Academy** | 11 beginner lessons (network, web, malware, ransomware, social engineering, authentication, encryption, firewalls, privacy, forensics, ethical hacking) with progress tracking. |
| **Quizzes** | 2 quiz sets (13 questions) with explanations; scores saved. |
| **Threat Library** | 10 common threats: what, how to spot, how to defend (searchable). |
| **Dashboard** | Counts and history from your real activity only. Empty until you use the tools. |
| **Security Reports** | A report built from your real activity with rule-based findings. Download as Markdown or JSON, or print/save as PDF. |
| **Optional server history** | Off by default. When on, a copy of your history is stored in SQLite under a random anonymous token (no accounts). One click deletes it. |

## Privacy by design
No accounts, no analytics, no external fonts or scripts. Passwords and file contents never leave the browser.
Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#what-runs-where-privacy-matrix).

## Technologies
- **Frontend:** React 18, Vite, React Router (hash routes), Lucide icons, plain CSS (Liquid Glass design: Clay Brown `#6B352A`, Soft Butter `#FFF1A6`)
- **Backend:** Python, FastAPI, Pydantic v2, SQLite (`sqlite3`), Uvicorn
- **Testing/quality:** pytest, Node built-in test runner, Playwright (manual integration runs), ruff

## Project structure
```
CyberGuard/
├── src/                     React app (pages, components, lib, data, api)
├── public/_headers          Security headers for Netlify
├── backend/
│   ├── app/                 FastAPI app (config, security, schemas, repository, services, routers)
│   └── tests/               pytest tests
├── docs/                    ARCHITECTURE.md, THREAT_MODEL.md, DEPLOYMENT.md, CV_DESCRIPTION.md
├── PROJECT_STATUS.md        Current progress and known issues
└── package.json, vite.config.js, .env.example
```

## Installation and running
Requirements: Node 22+, Python 3.10+.

**Backend**
```
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.asgi:app --reload                         # http://localhost:8000/docs
```
**Frontend** (new terminal, project root)
```
npm install
cp .env.example .env          # VITE_API_URL=http://localhost:8000
npm run dev                   # http://localhost:5173
```
The password checker, file checker, lessons, quizzes and reports work without the backend. The URL checker needs it.

## API
Interactive documentation: `http://localhost:8000/docs` (development only).
| Method and path | Purpose | Token |
|---|---|---|
| `GET /api/v1/health` | Is the API up | no |
| `POST /api/v1/url/analyze` | Analyze URL text (saved only if a token is sent) | optional |
| `GET /api/v1/url/history` | Recent URL checks | yes |
| `POST, GET /api/v1/files/checks` | File name, size, SHA-256, result | yes |
| `POST, GET /api/v1/password-checks` | Score and label only | yes |
| `POST, GET /api/v1/quiz/results` | Quiz scores | yes |
| `GET /api/v1/progress`, `PUT /api/v1/progress/lessons/{id}` | Lesson progress | yes |
| `GET /api/v1/dashboard` | Summary from stored activity | yes |
| `DELETE /api/v1/data` | Delete everything for the token | yes |

"Token" means the `X-Client-Token` header (a random secret created by the browser, not an account).
Errors use `{"detail": "message"}` with status 401, 404, 413, 422, 429, 503 or 500.

## Testing
```
npm test                                  # frontend unit tests (28)
cd backend && python -m pytest            # backend tests (incl. endpoint tests)
```
**Results recorded in the development sandbox:**
| Suite | Result |
|---|---|
| Backend `pytest` | 141 passed, 1 skipped (`tests/test_api.py`: FastAPI/httpx could not be installed there) |
| Frontend `npm test` | 28 passed |
| Browser checks (Chromium, headless; 95 checks across 3 runs) | all passed |
| `ruff` bug and security rules | clean |

Caveats: the browser checks used a test stand-in for React Router and Lucide icons and a stand-in HTTP server that uses the
real analyzer, validation, token rules and SQLite layer (not FastAPI itself). **You should run the full suite on your
machine**, including `backend/tests/test_api.py` and `npm run build`.

## Security
**Implemented:** strict input validation (unknown fields refused, size limits), parameterized SQL, per-user data isolation,
hashed anonymous tokens, CORS allow-list, per-IP rate limiting, request size limit (also for chunked bodies), security headers
(CSP, nosniff, frame deny, no-referrer, HSTS in production), generic error messages, log sanitising (no bodies, query strings
or tokens), secrets from environment variables only, docs off in production, validated browser storage, React output escaping.
See [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

### Security limitations
CyberGuard is **not** claimed to be fully secure. Key limits (full list in the threat model):
- FastAPI endpoints and the production frontend build are not yet executed in a real environment; no penetration test or independent review.
- The anonymous token is a bearer secret in browser storage; losing it loses access, and anyone with it can read that history.
- URL analysis is heuristic: it can miss attacks and give false alarms. **Low does not mean safe.** The server operator sees the URLs sent for analysis.
- A matching hash proves a file equals the hash you have, not that it is trustworthy.
- Rate limiting is in-memory and per process; DDoS protection must come from the hosting layer.
- Dependencies have not been scanned (`npm audit` / `pip-audit` need network access).
- Local history can be edited by its owner, so reports are a learning summary, not evidence.

## Deployment
See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): local run, connecting frontend and backend, environment variables, static
hosting, Python hosting, free-plan limitations (SQLite needs persistent storage) and a post-deploy test checklist.

## Screenshots
Add your own screenshots to `docs/screenshots/` (see the list in that folder) and link them here:
`![Dashboard](docs/screenshots/dashboard.png)`

## Future improvements
Reputation-API option (optional, key kept in backend env), expiry for old anonymous clients, shared rate-limit store,
token-based export/import of history across devices, streaming hash for very large files, self-hosted fonts,
accessibility audit, CI with dependency scanning, container image.

## Disclaimer
CyberGuard is an educational, defensive project. Use security knowledge only on systems you own or have written permission to test.
