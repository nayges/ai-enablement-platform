# Security

- **Authentication:** JWT HS256 signed with `JWT_SECRET`. Production refuses to issue or accept tokens without a secret of 32+ characters, and returns 503. Tokens carry `sub`, `org`, `role`, `iss`, `iat` and `exp` (60 min by default). On every request the user is re-read from the database, so role changes and deactivation apply immediately.
- **Demo login** (`POST /api/auth/demo-login`) exists only in `APP_MODE=demo` and returns 404 otherwise. Seeded personas have no password. Demo mode uses a built-in, clearly labeled signing secret, so bind it to localhost only, as the compose file does.
- **Passwords:** PBKDF2-HMAC-SHA256 (310k iterations by default), compared in constant time.
- **Authorization:** four roles. Every query is scoped to the caller's organization, and cross-tenant IDs return 404 (tested).
- **AI data handling:** the assistant receives only aggregates (scores, counts, use-case titles, the top prompt title). It never receives employee names, comments or credentials, and a test asserts this. Input is capped by `AI_MAX_INPUT_CHARS`. Prompts are not stored, and the audit log records only provider, fallback and character count.
- **Hardening:** strict schemas, request size limit, per-IP rate limits (stricter on login), security headers and CSP (nginx CSP for the SPA), and CORS allow-listing.
- **Secrets:** nothing secret is committed. `.env` is gitignored, and CI runs gitleaks across the full history.
- **Known gaps:** in-memory rate limiter, no token revocation or refresh, no MFA/SSO. See the README limitations.

Report issues privately to the repository owner.
