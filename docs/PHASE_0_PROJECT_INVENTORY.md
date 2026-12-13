# Phase 0 Project Inventory

## Repository state inspected

Inspection date: 2026-12-01 (Asia/Kolkata).

| Area | Current contents and status |
|---|---|
| `backend/app/main.py` | FastAPI application; API prefix is `/api/v1`; includes auth, hospitals, users, roles, research, analytics and audit routers. Also exposes health, RBAC-check and hospital-access-check routes. |
| `backend/app/api/v1/` | Seven routers: authentication, hospitals, users, roles, research, analytics and audit logs. There are no federation, training executor, model registry or settings routers. |
| `backend/app/models/`, `schemas/`, `services/` | SQLAlchemy models for users, hospitals, roles, permissions, role assignments, refresh tokens, audit logs and research datasets/experiments; corresponding Pydantic DTOs and audit service. |
| `backend/migrations/` | Alembic migration tree is present. Phase 0 did not modify database schemas or migrations. Applying migrations was not verified because PostgreSQL access is blocked in this environment. |
| `backend/tests/` | Four test modules cover authentication, RBAC, audit logs and tenant isolation. They require a PostgreSQL test database named `healthcare_test_db`. |
| `dashboard/app.py` | Was deleted in the working tree. Restored from `dashboard/app_backup.py`; the backup text matches the tracked legacy file. The backup file remains in place. |
| `dashboard/app_backup.py` | Legacy Streamlit readmission evaluation dashboard. It reads local `results/` artifacts and has Overview, Model Performance, Confusion Matrix, Error Analysis, Explainability, and Privacy & Methodology views. |
| `dashboard/api_client.py`, `dashboard/assets/` | API client and SVG assets exist, but they are not used by the restored legacy dashboard entrypoint. |
| `clients/`, `server/` | `clients/federated_client.py` and `server/federated_server.py` implement the earlier Flower simulation/prototype. They are separate from production FastAPI federation services. |
| `healthcare_flower/` | Not present. |
| `data/` | Contains data preparation/model scripts and raw/processed CSVs. Raw data is ignored by Git. The React frontend must not access this directory directly. |
| `results/` | Contains local evaluation artifacts, including model metrics, comparisons, confusion matrices, predictions, error-analysis files and feature importance. These are local research artifacts, not model-registry records or production federation results. Review files for row-level data before exposing any through an API. |
| React/Vite frontend | No `package.json`, Vite config, React source tree or frontend lockfile exists. React is planned, not currently runnable. |
| Environment files | Root `.env` and `backend/.env` exist locally and are ignored. Values were not read or copied. Backend settings require DB and JWT variables; see README for variable names. |

## Legacy dashboard recovery

The missing entrypoint is a working-tree deletion (`D dashboard/app.py`). `dashboard/app_backup.py` was compared against `git show HEAD:dashboard/app.py`; their decoded text is identical. The smallest safe recovery was to copy that source back to `dashboard/app.py`, leaving the backup untouched. This restores the legacy Streamlit path documented by the README without changing its research logic.

`dashboard/app.py` passed Python syntax compilation. A Streamlit `AppTest` smoke attempt did not complete in the available runner, so a browser-level rendering check remains outstanding. The local research artifacts remain in `results/`; no artifact contents were exposed during inventory.

## FastAPI/OpenAPI baseline

- `backend/app/main.py` creates the FastAPI application with title from settings and version `1.0.0`.
- FastAPI uses `/api/v1` for versioned routers. `/`, `/health`, and `/health/database` are outside that prefix.
- `app.openapi()` imported successfully in-process and generated `docs/api/openapi.json`: 26 paths, 32 operations, 20 component schemas. The JSON was parsed after generation.
- OpenAPI HTTP retrieval through a live socket was not possible in this runner. The generated document is FastAPI's own `app.openapi()` output, which backs `/openapi.json`.
- OpenAPI currently declares bearer authentication but does not declare most `401`, `403`, `404`, `409`, or `503` runtime responses. The endpoint matrix records source-level authorization/errors separately from declared OpenAPI status codes.
- `CORSMiddleware` is not configured. Direct browser requests from a separate Vite origin are not yet established.

## Authentication and token transport decision

Current contract, retained for migration compatibility:

1. `POST /api/v1/auth/login` accepts email/password and returns `access_token`, `refresh_token`, and `token_type` in JSON.
2. The access token is a bearer JWT with `sub`, `hospital_id`, `type`, `jti`, `iat`, and `exp`. Default lifetime is 15 minutes.
3. The refresh token is an opaque value returned in JSON, stored hashed in PostgreSQL, rotates on `POST /auth/refresh`, and defaults to a 7-day lifetime.
4. `GET /auth/me` returns identity, hospital ID, active state, roles and permissions. The JWT does not carry roles/permissions; FastAPI resolves permissions server-side for each protected request.
5. `POST /auth/logout` accepts the refresh token in JSON and revokes it. Existing access JWTs are not revoked immediately; they remain usable until expiration.

There is no HttpOnly-cookie refresh flow, CSRF mechanism, or CORS policy in the current backend. Do not silently change the backend token contract. For the first React foundation, keep both tokens in memory only and accept that a full browser reload requires signing in again. Do not use `localStorage`. A future BFF/HttpOnly-cookie design would require a separately approved API contract change and CSRF/CORS design.

## RBAC and tenant scope

`get_current_user` validates the bearer JWT, confirms the user and hospital remain active, and checks the JWT hospital ID against the stored user. Permission checks query current role/permission assignments from the database. Cross-hospital hospital-detail access requires `platform:manage`; audit and research list endpoints apply hospital scoping for non-platform admins. User list/detail endpoints also exclude platform-scope users from hospital-admin results.

The seeded roles are `SUPER_ADMIN` (platform scope), `HOSPITAL_ADMIN`, `HOSPITAL_IT_ADMIN`, `DATA_ANALYST`, and `DOCTOR` (hospital scope). See `backend/seed_rbac.py` and the endpoint permission matrix for their seeded permission mappings.

## Verification results

| Check | Result |
|---|---|
| Restore legacy `dashboard/app.py` from matching backup | Completed; backup retained. |
| Compile restored Streamlit entrypoint | Passed. |
| Import FastAPI app and generate OpenAPI | Passed in-process. |
| Live Uvicorn startup | Not verified: process did not produce a usable local endpoint in this sandbox; an earlier attempt reported Windows Application Control blocking SQLAlchemy's `_row_cy` extension. |
| HTTP request to local Uvicorn | Blocked by sandbox socket policy (`WinError 10013`). |
| Backend tests | `17` collected; all `17` errored during fixture setup when trying to connect to `127.0.0.1:5432` (`WinError 10013`). No test passed or failed at an application assertion. |
| Migration application / database health | Not verified; requires PostgreSQL access. |
| React build/dev command | Not applicable; no React/Vite project configuration exists. |

