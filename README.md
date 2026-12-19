# Employee & HR Wellbeing Portal

A local full-stack exercise using synthetic data. Employees can save a partial check-in, resume it and see their latest submitted answers and score. HR can inspect monthly participation and qualifying averages for their organization or one team. This fictional assessment has no clinical or diagnostic meaning.

**Verified runs.** All three Compose services reported healthy. All 17 backend tests passed in Docker with one deprecation warning. Both Playwright journeys passed against a separate Compose project with a new PostgreSQL volume. See the [validation record](docs/implementation-notes.md) for details.

## Getting started

Use Docker with Linux containers and a Compose version that supports `up --wait`. Start in the directory containing `compose.yaml`. The first build requires network access to container images, npm and PyPI.

```sh
docker compose config --quiet
docker compose up --build -d --wait
docker compose ps
```

Open [the portal](http://localhost:5173), [Swagger UI](http://localhost:8000/docs) or [the health endpoint](http://localhost:8000/health). For startup errors, run `docker compose logs backend frontend db`. Stop with `docker compose stop`. PostgreSQL data remains in a named volume.

No environment file is required. Optional overrides are listed in [.env.example](.env.example).

| Variable | Default | Meaning |
|---|---|---|
| POSTGRES_PASSWORD | local-demo-only | Local DB password, use URL-safe characters and set before first initialization |
| WEB_PORT | 5173 | Frontend loopback port |
| API_PORT | 8000 | Backend loopback port |

The backend receives `DATABASE_URL` from Compose. PostgreSQL has no published host port. Changing the password variable does not rotate credentials on an existing volume.

## Demo accounts

All accounts use **DemoOnly!26** for local testing only. All names and credentials are fictional.

| Email | Role | Scenario on a fresh seed |
|---|---|---|
| alex@acme.test | Employee | No check-ins, start here |
| sam@acme.test | Employee | Partial draft and an October result |
| engineering1@acme.test | Employee | Repeat submissions, December result and later draft |
| hr@acme.test | HR | Acme Corporation |
| product6@beta.test | Employee | Blank check-in in Beta Corporation |
| product1@beta.test | Employee | Multiple submissions and a draft |
| hr@beta.test | HR | Beta Corporation |

Submissions use the actual server time. Only submissions in November 2026 affect the dashboard.

## Architecture

- **React, TypeScript and Vite** build the interface. Nginx serves static files and proxies same-origin `/api/` calls. Fetch sends the session cookie. There is no cross-origin API permission required. For local frontend development, run `npm ci` then `npm run dev` inside `frontend` with only the database and backend running on default ports.
- **FastAPI and Pydantic** validate requests, enforce role dependencies and restrict response fields. The API exposes login, logout, current profile, read/write check-ins and the HR dashboard. [OpenAPI](http://localhost:8000/openapi.json) describes the contracts.
- **SQLAlchemy Core and psycopg** manage PostgreSQL connections, transactions and parameterized SQL. The schema uses foreign keys, constraints, a partial unique draft index and a trigger protecting submissions.
- **Startup** waits for PostgreSQL, applies [schema.sql](backend/schema.sql), seeds an empty database in one transaction and starts Uvicorn. The frontend waits for backend health. Subsequent starts preserve data. This is an initial schema, without automatic upgrades of previous schema versions.

## Reporting and business rules

The fixed reporting window is **2026-11-01 00:00 UTC inclusive through 2026-12-01 00:00 UTC exclusive**. All employees are eligible. HR accounts are excluded. Team membership is fixed.

| Organization | Team | Respondents / eligible |
|---|---|---|
| Acme Corporation | Engineering | 7 / 10 |
| | Marketing | 3 / 8 |
| | Operations | 0 / 5 |
| | Empty Team | 0 / 0 |
| Beta Corporation | Product | 5 / 10 |
| | Support | 1 / 8 |

- Each employee can keep one draft with zero to three integer answers from 0 to 10. Only explicit saves persist partial work. Submission requires all answers. The server calculates `sum(answers) × 10 / 3` and rounds to one decimal. Each form uses one UUID, including retries. Submitted records cannot be overwritten through the API.
- For each eligible employee the query selects the latest **submitted** row inside the window, breaking equal timestamps by descending UUID. A later draft or out-of-window submission cannot displace it. The mean uses the stored scores of distinct respondents. Acme starts with 10/23, 43.5% participation and a 68.0 mean.
- A zero denominator yields null participation and “No eligible employees”. Zero submissions with eligible employees yields 0.0%. Below five respondents the backend omits the average and the UI shows “Insufficient responses”.

## Security and privacy

Passwords use scrypt with individual salts. An opaque session cookie is HttpOnly, SameSite=Strict and expires after eight hours. Only its digest is stored. Logout revokes the session. The server resolves the employee, role and organization on each private request. The employee write path checks the owner and draft state inside the transaction. Team names are validated inside the current organization. The HR response contains team names and aggregates only.

This is a local HTTP demo. Production would need TLS, Secure cookies, deployment secrets, login throttling and operational controls. A five-person threshold reduces disclosure but comparisons between overlapping groups, counts and outside knowledge can still support inference.

## Testing

Run the backend suite from the repository root. Rebuild the image after changing tests because Compose copies the sources into the image at build time.

```sh
docker compose up --build -d --wait
docker compose exec backend python -m pytest -q
```

The database tests create a unique schema in an outer transaction and roll it back. Individual tests use savepoints. TestClient overrides the connection dependency, keeping the API tests in the same isolated schema.

To review a running portal without saving or submitting answers, open a terminal in `frontend` and run `npm ci`, `npx playwright-core install chromium` and `npm run test:review`. The check expects the documented synthetic accounts, original seed scenarios and the latest frontend at http://127.0.0.1:5173. Set `BASE_URL` for another origin. Set `CAPTURE_DIR` to an output folder to save screenshots. It creates and revokes demo login sessions.

The browser journey writes synthetic data. Use a **separate** Compose project with its own volume and ports. In a new PowerShell terminal at the project root, with Node 22 and npm available, run

```powershell
$env:WEB_PORT = "15173"
$env:API_PORT = "18000"
docker compose -p wellbeing-ui up --build -d --wait
Set-Location frontend
npm ci
npm run build
npx playwright-core install chromium
npm run test:ui
Set-Location ..
docker compose -p wellbeing-ui stop
```

On POSIX shells use `export WEB_PORT=15173 API_PORT=18000` and `cd` in place of PowerShell navigation. The browser test defaults to http://127.0.0.1:15173. Use a fresh test project name for a fresh dataset. No volume removal is needed.

## Design and Figma

The team dashboard and employee screens follow the manually created [Figma design](https://www.figma.com/design/HGHDCTKRQemsEKDWsN674W/Emloyee---HR-Wellbeing-Portal?node-id=2-4). The official Figma MCP supplied the geometry and styles of six desktop frames. React renders native controls, rating groups, metric cards and progress bars. CSS adapts navigation, grids and scales for small screens. Intentional differences include showing submitted answers, corrected spelling, one primary purple, stronger secondary contrast and data-driven percentages.

## Assumptions and limitations

Only the latest individual result is presented. The fixed month applies to HR only. Refresh restores saved drafts. Unsaved changes live in component state, including after a failed save, and are lost on reload or logout. Concurrent edits of the same draft use the last successful save. The frontend uses the dependency versions recorded in `frontend/package-lock.json`.

## Time spent

I spent approximately 3 hours and 30 minutes on this exercise.

## AI assistance

ChatGPT supported planning. Codex assisted with implementation, tests and documentation, including the read-only Figma MCP inspection. Verification included independent scoring calculations, database constraints, HTTP access checks, browser measurements and end-to-end tests. The [implementation notes](docs/implementation-notes.md) distinguish the local Compose results from separate checks run by the agent.
