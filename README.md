# FederatedHealthcarePrivacy

FederatedHealthcarePrivacy is an academic healthcare research prototype with two distinct parts: a FastAPI service for authenticated platform operations and a legacy Streamlit app for local readmission-model analysis. The Flower client/server under `clients/` and `server/` are simulations; they are not production federation services.

## Current implementation baseline

- **Backend:** FastAPI under `backend/app/`, API prefix `/api/v1`. Existing areas include authentication, hospitals, users, role inspection, research metadata/experiment drafts, aggregate research analytics, and read-only audit logs.
- **Legacy dashboard:** `dashboard/app.py` displays local artifacts from `results/` for research analysis. It is not the future React administration UI and does not provide production federation monitoring.
- **React dashboard:** a Phase 1 React + TypeScript/Vite administration shell is in `frontend/`. It contains login, overview, hospitals, users, read-only roles, and audit logs. It is additive; it does not replace Streamlit.
- **Database:** PostgreSQL through the FastAPI backend only. Browser clients and Streamlit must not connect directly to PostgreSQL.
- **Research and clinical scope:** research artifacts and metrics are not clinical validation, patient-specific advice, or deployment approval. Federated learning alone is not a privacy guarantee.

## Phase 0 artifacts

- [Project inventory](docs/PHASE_0_PROJECT_INVENTORY.md)
- [Backend gaps and readiness](docs/PHASE_0_BACKEND_GAPS.md)
- [OpenAPI schema generated from the FastAPI app](docs/api/openapi.json)
- [Endpoint and permission matrix](docs/api/endpoint-permission-matrix.md)
- [Dashboard page-to-API mapping](docs/api/dashboard-page-api-mapping.md)
- [Phase 1 implementation notes](docs/PHASE_1_IMPLEMENTATION.md)
- [Phase 1 verification report](docs/PHASE_1_TEST_REPORT.md)
- [Phase 1 role verification matrix](docs/PHASE_1_ROLE_VERIFICATION.md)

These documents distinguish implemented API behavior from partial and missing capabilities. UI mockups and attached design references are visual guidance, not evidence that their displayed sample values exist in the platform.

## Local setup

The commands below are setup instructions, not a claim that the current sandbox successfully ran the services. The Phase 0 environment could not open local network sockets or connect to PostgreSQL; see the verification section below.

Create a virtual environment from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

The old Streamlit research dashboard has additional legacy dependencies listed in `dashboard/requirements.txt` and the root `requirements.txt`. Install those only when working on that app.

Configure `backend/.env` for the local PostgreSQL installation. The backend settings use the current working directory to locate `.env`, so start the API from `backend/`. Required variable names include `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `MIGRATION_DB_USER`, `MIGRATION_DB_PASSWORD`, and `JWT_SECRET_KEY`. Do not commit secrets or paste them into logs/issues.

Start the API from the repository root:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

When the API is running, its interactive documentation is at `http://127.0.0.1:8000/docs`, and the generated schema is at `http://127.0.0.1:8000/openapi.json`. Root-level health routes are `/health` and `/health/database`.

Run the legacy Streamlit research dashboard from the repository root:

```powershell
..\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

Run backend tests from `backend/` after PostgreSQL and the test database are available:

```powershell
..\.venv\Scripts\python.exe -m pytest -q
```

## React development

Install and start the frontend from `frontend/` with Node.js 20+ and npm:

```powershell
Set-Location frontend
npm install
npm run dev
```

Vite listens on `127.0.0.1:5173` and proxies `/api` and `/health` to `http://127.0.0.1:8000` by default. Set `API_PROXY_TARGET` to change the development backend origin. `VITE_API_BASE_URL` defaults to `/api/v1`; do not place credentials in Vite variables. Run checks with `npm run build` and `npm test` from `frontend/`.

The frontend keeps access and refresh tokens in memory to match the existing JSON token API and Phase 0 security decision. Reloading the browser ends the session and requires login again; no token is persisted in browser storage. Same-origin proxying is the deployment arrangement until a separately reviewed cookie/BFF design exists.

## Authentication and frontend integration baseline

- `POST /api/v1/auth/login` currently returns access and refresh tokens in JSON. Access tokens are bearer JWTs with a default 15-minute lifetime; refresh tokens rotate and default to a 7-day lifetime.
- `GET /api/v1/auth/me` returns the signed-in user's identity, hospital, active state, roles, and permissions. FastAPI resolves permissions from the database for protected requests; frontend navigation is not an authorization boundary.
- `POST /api/v1/auth/logout` revokes the refresh token. Existing access tokens remain valid until their expiration.
- The backend has no CORS middleware or HttpOnly-cookie refresh flow. For the first React foundation, preserve this contract, keep tokens in memory (not `localStorage`), and use a same-origin proxy in production. Configure an explicit local Vite origin if direct local browser requests are needed. A cookie/BFF change requires its own API and CSRF design.
- React calls the existing FastAPI API for supported features. Federation monitoring, live training orchestration, and model registry are explicitly unavailable in this phase.

## API capability boundaries

Hospitals and user management, role inspection, audit listing, and research metadata/experiment drafts have partial or implemented endpoints. Federation monitoring, production training execution/round telemetry, model registry/review, and settings workflows do not have production API routes yet. Do not show mock values as platform status. The complete per-page contract, scope rules, DTOs, and missing APIs are in the Phase 0 documents above.

## Verification record

Phase 0 verification on 2026-12-01:

- `dashboard/app.py` was restored from the matching `dashboard/app_backup.py` source and passed `python -m py_compile`.
- FastAPI imported in-process and generated `docs/api/openapi.json` successfully (26 paths, 32 operations, 20 component schemas). Live HTTP retrieval was not verified.
- Backend tests collected 17 tests, but all 17 errored during database fixture setup because this environment denied the PostgreSQL socket to `127.0.0.1:5432` (`WinError 10013`). No test reached an application assertion; this is not a passing test run.
- A live Uvicorn/HTTP check and migration/database check could not be completed under the sandbox's local socket/Application Control restrictions. Re-run these checks in the project's normal Windows environment with PostgreSQL available.
- No React code was started during Phase 0.

## Research dataset note

The current research task in the FastAPI contract is diabetes-specific hospital readmission prediction, including the `readmit_30d` target and a reference to the UCI Diabetes 130-US Hospitals (1999–2008) dataset. The legacy Streamlit dashboard and local `results/` artifacts may reflect a separate earlier experiment. Keep those sources clearly identified and do not imply that a local artifact is a registered model, a federated run, or clinical evidence.

## License

There is no `LICENSE` file in this checkout; confirm the intended license before distributing the project.
