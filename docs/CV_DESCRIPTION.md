# Academic CV description (draft, edit to match what you can explain)

**CyberGuard: Defensive Cybersecurity Learning Toolkit** (personal project, 2026)
Built a full-stack web application (React, Python/FastAPI, SQLite) with a URL phishing-indicator analyzer, a browser-only
password strength checker, a SHA-256 file integrity checker, a phishing awareness module with quizzes, and security
reports generated from real user activity. Applied secure-development practices from the OWASP Top 10 and API Security
Top 10: input validation, parameterized queries, rate limiting, CORS allow-listing, security headers, privacy-by-design
(no accounts; passwords and file contents never leave the browser). Wrote a threat model, architecture and deployment
documentation, and an automated test suite (backend unit/security tests and frontend unit tests).
The project is an educational tool: its URL analysis is heuristic, and it has not had an independent security review.

## Before you use this text
- Replace the numbers or tools only with what you actually ran on your own machine.
- Be ready to explain: how the URL checks work and their limits, why hashing happens in the browser, what the anonymous
  token is and is not, and what is listed under "remaining risks" in `THREAT_MODEL.md`.
- Do not claim the app is "secure" or "tested in production". It has not been deployed or penetration tested.
