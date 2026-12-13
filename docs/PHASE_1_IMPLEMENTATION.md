# Phase 1 — React shell and existing API integration

## Scope delivered

The additive React + TypeScript/Vite application lives in `frontend/`. It provides login, a protected application shell, permission-aware navigation, and API-backed Overview, Hospitals, Users, Roles (read-only), and Audit Logs pages. It does not replace `dashboard/app.py`, the Flower/FedAvg research workflow, or the FastAPI authentication/RBAC implementation.

## Frontend structure

- `src/app/`: router and TanStack Query provider.
- `src/components/`: shared page, status, form, confirmation, loading/empty/error, sidebar, and header components.
- `src/features/`: auth, overview, hospitals, users, roles, and audit pages.
- `src/layouts/`: responsive administration shell.
- `src/lib/`: API transport and in-memory session store.
- `src/routes/`: authenticated, permission-guarded routes and forbidden page.
- `src/styles.css`: shared light-content/navy-sidebar design system and responsive breakpoints.

## API integrations

| Feature | Existing API usage | Boundary / unavailable behavior |
|---|---|---|
| Login/session | `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` | JSON tokens remain in memory. Refresh on protected-request 401; logout clears the client session and requests revocation. Reload requires a fresh login. |
| Overview | `/health`, `/health/database`, `/hospitals`, `/hospitals/{id}`, `/users/summary`, `/audit-logs` | Only endpoints permitted by current account are requested. Federation, live training and registry show unavailable/not implemented. |
| Hospitals | `GET/POST /hospitals`, `GET/PATCH /hospitals/{id}`, `PATCH /hospitals/{id}/status` | FastAPI requires `platform:manage` for writes/listing; a non-platform account can request its own hospital detail. Search/filter/page over the list are client-side because the API has no server-side parameters. |
| Users | `GET/POST /users`, `GET /users/summary`, `GET/PATCH /users/{id}`, `GET /roles` | List is selected-hospital scoped; filters/page are client-side. Creation restricts roles to backend-returned hospital roles and excludes roles disallowed by the known backend grant rule. Role changes, password reset and activity history are not implemented by API. |
| Roles | `GET /roles`, `GET /users/summary` | Read-only; permission mappings are exactly those returned by FastAPI. Counts are based on summary fields, not summed assignments. |
| Audit | `GET /audit-logs` | Read-only. Uses server-side page/date/action/status/actor/hospital filters where supported; free-text search is over current page only. Sensitive-looking metadata keys are omitted from details. |

The backend remains the authorization authority. Frontend guards are usability controls and do not substitute for API checks. No SQL connection exists in the frontend.

## Configuration and run commands

From `frontend/`, use `npm install`, `npm run dev`, `npm run build`, and `npm test`. Vite listens at `127.0.0.1:5173`, proxies `/api` and `/health` to `API_PROXY_TARGET` (default `http://127.0.0.1:8000`), and uses `VITE_API_BASE_URL=/api/v1` by default. See `.env.example`. Do not put secrets in `VITE_*` variables.

## Contract limitations

- `/auth/me` supplies roles and permissions; backend permission checks are performed on every protected request.
- Tokens are held only in memory, matching the current JSON contract. Reload persistence is intentionally unavailable without a cookie/BFF contract change.
- Hospital and user endpoints return unpaginated collections. Current client-side slicing does not reduce server response size.
- API lacks user last-login and activity endpoints, a user role mutation route, password reset workflow, and federation connection telemetry.
- Research metadata is available elsewhere in the API, but this administration shell does not invent live training runs, metrics, models, or federation connectivity.
- No backend schema, endpoint, token contract, or Streamlit/Flower workflow was changed for Phase 1.
