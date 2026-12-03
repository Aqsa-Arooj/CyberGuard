# CyberGuard Threat Model

This is a basic, honest model for a learning project. Adding these controls does **not** make the
application fully secure. No penetration test or independent review has been done.

## 1. Data handled
| Data | Sensitivity | Where |
|---|---|---|
| Passwords typed into the checker | High | Browser memory only |
| File contents | High | Browser memory only, during hashing |
| URLs the user analyzes | Medium (may hold tokens in query strings) | Sent to the API for analysis; stored (cleaned) only if server history is ON |
| File names + SHA-256, scores, progress | Low–medium | localStorage; server only if ON |
| Anonymous client token | Medium (grants read access to that history) | localStorage; hash on server |
| Server logs | Low | Method, path, status, duration. No bodies, query strings or tokens |

## 2. Assets worth protecting
User privacy, availability of the API, integrity of stored history, and the trustworthiness of the
analysis results (a wrong "Low" could mislead someone).

## 3. Threats, weak points and controls
| # | Threat | Weak point | Control in place | Tested |
|---|---|---|---|---|
| 1 | SQL injection | Any query using user text | Parameterized SQL; table names only from a fixed list; strict input models | Yes (unit) |
| 2 | XSS | Rendering user/URL text | React escapes all text; no `innerHTML`/`eval`; API sends `application/json` with CSP `default-src 'none'`; URLs never shown as links | Yes (browser) |
| 3 | Reading another user's history | Token is the only identity | 256-bit random token, only its hash stored, every query filtered by client id | Yes (unit); HTTP layer test written, not yet run |
| 4 | Guessing tokens | Client chooses the token | Format + variety rules refuse toy tokens; real tokens have 256 bits | Yes |
| 5 | Mass requests / DoS | Public endpoints | Per-IP rate limit, 16 KB body limit (also chunked), URL length cap, history cap per user, client cap | Yes (middleware, unit) |
| 6 | Storage exhaustion | Anonymous writes | Caps per table per user and total clients | Yes |
| 7 | SSRF / attacker-chosen requests | URL analysis feature | The analyzer only parses text. It makes no network calls (a test blocks sockets) | Yes |
| 8 | Malicious file upload | File checker | Files are never uploaded or executed; only hashed in the browser | Yes |
| 9 | Password disclosure | Password checker | Analysis in the browser; API has no password field; only score is ever stored | Yes |
| 10 | Log forging / log leaks | Logging request paths | Control characters replaced; no query strings, bodies, tokens | Yes |
| 11 | Information leakage in errors | Exceptions | Generic 500 message; details only in server log | Written, not yet run |
| 12 | Cross-origin abuse | Browser calls API | CORS allow-list; `*` refused; no cookies/credentials used | Written, not yet run |
| 13 | Clickjacking, MIME sniffing | Browser | `X-Frame-Options`, `nosniff`, `Referrer-Policy`, HSTS in production | Yes (headers) |
| 14 | Tampered/corrupt localStorage | Browser storage | Loaded data is validated; error boundary | Yes (browser) |
| 15 | Third-party tracking | External fonts | No external font service; no analytics | Yes |

### OWASP mapping (summary)
- **Top 10:** A01 access control (client-scoped queries), A03 injection (parameterized SQL, validation),
  A04 insecure design (privacy by design, opt-in storage), A05 misconfiguration (CORS allow-list, docs off in production, headers),
  A09 logging (safe logging). A02/A06/A07/A08 are only partly covered. See remaining risks.
- **API Top 10:** API1 object-level authorization (client-scoped), API3 property-level (`extra=forbid`),
  API4 resource consumption (limits), API7 SSRF (none), API9 inventory (OpenAPI, hidden in production).

## 4. Remaining risks (not solved)
1. **The FastAPI HTTP layer has not been executed yet in the development sandbox** (no package install possible), nor has the fixed backend been redeployed on Vercel. Endpoint tests exist (`backend/tests/test_api.py`) and must be run.
2. **The token is a bearer secret in localStorage.** Any XSS, browser extension or shared computer can read it. It is not an account: no recovery, no revocation except "Delete all my data".
3. **The server operator can see every URL sent for analysis** (even if not stored), and the IP address of requests in infrastructure logs.
4. **Rate limiting is per-process and in memory.** It resets on restart, is not shared across instances, and depends on the correct client IP. Behind a proxy it must be started with `--proxy-headers` and a trusted forwarded-IP setting, otherwise all users look like one IP. A distributed attack is not stopped.
5. **URL analysis is heuristic.** It reads the text only (no DNS, no visit). It understands browser-style IP forms (octal, hex, decimal, short) and flags private/local addresses and local host names, but it cannot know what a normal-looking domain resolves to (for example a public name that points at 127.0.0.1). Brand checks use a short built-in list, regional endings such as `.de` are not judged, and ownership cannot be verified, so results say "Unverified brand-like domain". It can miss attacks (new domains, brands not in the list, compromised legitimate sites) and flag legitimate ones. It uses no reputation data. A Low result does not mean safe. Shorteners cannot be expanded.
6. **A hash proves "same as the hash I have", not "trustworthy".** If the hash comes from the same untrusted place as the file, an attacker can change both.
7. **Local data can be edited by its owner**, so reports are a learning summary, not tamper-proof evidence.
8. **Dependencies have not been scanned** (`npm audit`, `pip-audit` need network access) and versions are ranges without a lockfile yet.
9. **Frontend security headers depend on the host.** `public/_headers` works on Netlify only; Vercel uses `vercel.json` (its CSP names the backend origin, which must be updated if that domain changes); GitHub Pages cannot set headers. The CSP keeps `style-src 'unsafe-inline'`.
10. **SQLite on free hosting** may lose data when the instance restarts. On Vercel the file is in `/tmp`, which is temporary and per instance. There are no backups.
11. **Not tested:** real mobile devices, browsers other than Chromium, screen readers, load/stress behaviour. No fuzzing, no penetration test.
12. **No central monitoring or alerting.**
13. **Password score is an estimate** based on length, character variety and simple patterns. It cannot know breach lists or an attacker's real tools, and it is not a guarantee. Passwords stay in the browser and only the score and label may be saved.
14. **File hashing is limited to 50 MB** because the whole file is read into memory (Web Crypto has no streaming). The limit protects phones; it is not a security boundary.
15. **Deleting server history needs the server.** "Delete all my data" always removes the browser copy; the server copy is removed only if the server confirms. On failure the page says so and the server copy may remain until a retry.
