# Implementation notes

## Scope and decisions

The portal uses synthetic data for two organizations. The assessment has no clinical or diagnostic purpose.

- **Access control.** FastAPI resolves the account, role and organization from an expiring server-side session. The browser holds an opaque HttpOnly, SameSite=Strict cookie. PostgreSQL stores the session digest. Employee queries use the authenticated owner. HR queries validate team membership within the authenticated organization and return aggregate fields only.
- **Check-ins.** A partial unique index allows one draft per employee. A draft can contain zero to three answers. A submission requires three integers from 0 to 10. The server computes the arithmetic mean times ten and rounds to one decimal using decimal half-up rounding.
- **Retries and concurrency.** The form keeps its UUID across retries. A transaction locks the employee row and allows an update only for a draft with the same owner. A repeated submission with the same UUID returns HTTP 409. A database trigger rejects updates to submitted rows. Two tabs editing the same draft use the last accepted save.
- **Reporting.** The interval starts at 2026-11-01 00:00 UTC and ends immediately before 2026-12-01 00:00 UTC. A correlated query selects the latest submission inside this interval for each eligible employee. Descending UUID breaks timestamp ties. HR accounts are excluded. A missing submission contributes to the eligible count only. A score of zero counts as a response.
- **Privacy.** The service averages the stored scores of distinct respondents. It omits the mean for groups with fewer than five respondents. Participation is null when nobody is eligible. Counts, overlapping groups and external information can still allow inferences.
- **Interface.** The desktop layout follows the manual Figma design. Mobile layouts use CSS Grid and Flexbox. The results view includes the employee's answers and distinguishes a new submission from a historical result. Failed saves retain the current input until reload or logout.
- **Deployment.** Nginx serves the Vite build and proxies same-origin API requests. Compose waits for PostgreSQL before starting the API. The seed initializes an empty database and preserves existing records on subsequent starts. The initial schema has no migration mechanism for older installations.

## Validation record

| Check | Observed result |
|---|---|
| Local Docker Compose | Configuration validation and build succeeded. PostgreSQL, FastAPI and Nginx reported healthy. |
| Backend suite inside Docker | `docker compose exec backend python -m pytest -q` reported **17 passed, 1 warning** in 2.91 seconds. Starlette's TestClient used a deprecated AnyIO alias. |
| Separate domain and persistence run | **14 passed** on temporary PostgreSQL 16.15. Coverage included all 1,331 integer answer combinations, half-up rounding, month boundaries, duplicate submissions and suppression. |
| Frontend build | TypeScript and Vite completed successfully. Docker installed dependencies with `npm ci`. |
| End-to-end browser tests | Both employee and HR journeys passed with `npm run test:ui` against the isolated `wellbeing-ui` Compose stack on ports 15173 and 18000. Compose created a new volume and reused cached image layers. The employee journey intentionally simulated one failed save before retrying through the API. |
| Separate browser review | Chromium verified session cookies, logout, role restrictions, team scope, filtered response fields, Inter loading and layout at seven widths from 320 to 1440 px. |

The Docker run covered 8 domain tests, 6 persistence tests and 3 API tests. The 14 tests in the separate run are included in that total.

## Scope of verification

The local Docker and end-to-end results come from the developer's terminal output. Codex assisted with implementation, tests and documentation and performed the separate database and browser checks. The browser review compared selected dimensions with measurements from the official Figma MCP. It did not include a full accessibility audit.

The application is a local exercise. The demo uses HTTP and synthetic credentials. It has no production TLS configuration, login rate limiting or automated schema upgrades. The [README](../README.md) lists the startup commands, demo accounts and isolated browser test procedure.
