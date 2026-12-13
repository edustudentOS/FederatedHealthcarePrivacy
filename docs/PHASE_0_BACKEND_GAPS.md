# Phase 0 Backend Gaps

Status is based on current FastAPI source, not on mockup labels.

## Immediately needed for the React migration

1. **CORS or same-origin proxy decision:** no CORS middleware is configured. Prefer a same-origin reverse proxy in production; for local Vite, configure an explicit allowed origin rather than wildcard credentialed access.
2. **User listing at scale:** `GET /users` supports a single `hospital_id` filter but has no pagination, search, role/status filters, or platform-wide listing mode. Platform-wide UI currently has to loop through hospitals. Add bounded server-side pagination/filtering and preserve permission/tenant checks.
3. **Hospital listing at scale:** `GET /hospitals` has no pagination or query filters.
4. **Status/error schemas:** FastAPI OpenAPI does not declare most runtime error responses (`401`, `403`, `404`, `409`, `503`) even though handlers/dependencies can return them. Add reusable error response schemas to improve generated client contracts.
5. **Authentication transport:** refresh token is JSON body-based, not an HttpOnly cookie. Keep current behavior for Phase 0; separately decide whether a BFF/cookie contract is approved for production React.
6. **Legacy evaluation artifact delivery:** the legacy Streamlit dashboard reads local `results/` files. React cannot access those filesystem artifacts. Identify an approved server-side artifact API and review result files for any row-level/patient-related information before serving them.

## Page-specific gaps

| Capability | Current status | Required backend work |
|---|---|---|
| Overview summary | **PARTIAL** | Existing hospital/user summaries, audit, research summary, health and analytics can supply parts of the view. Add a permission-aware overview aggregate if reducing frontend fan-out is desired. Federation and model registry remain unavailable. |
| Hospital management | **PARTIAL** | Existing CRUD-like create/read/update/status endpoints. Add pagination/search and organization address/contact fields if required. No federation client state, last active, connection history, or hospital user count aggregate. |
| User management | **PARTIAL** | Existing create/list/detail/profile/status update. No last login, search/pagination, activity endpoint, password reset/invitation, or role assignment/revocation. User list lacks platform-wide aggregation mode. |
| Role and permission inspection | **PARTIAL** | `GET /roles` returns role/scope/description/permissions, filtered to hospital roles for non-platform admins. No permission catalog endpoint, assigned-user counts, or users-per-role endpoint. Role mutations are absent; keep definitions read-only. |
| Audit logs | **PARTIAL** | Read-only filtered/paginated endpoint exists, with tenant isolation. No actor display name, category aggregation, export endpoint, or export audit event. Preserve database immutability. |
| Federation configuration and clients | **MISSING** | Add versioned federation configuration, hospital client registration, health/heartbeat and connection-event APIs. The current Flower client/server are simulation code, not production APIs. |
| Training and experiments | **PARTIAL** | Dataset metadata and experiment draft/list/detail/metrics/cancel endpoints exist. No executor, run/start endpoint, progress, round telemetry, generated metrics, or run errors. Never add fake progress. |
| Model registry | **MISSING** | Add immutable model/version metadata, provenance, evaluation evidence, review/approval states, intended use and limitations. Existing analytics artifacts are not registry records. |
| Research workspace | **PARTIAL** | Read-only dataset/experiment APIs, summary and analytics exist. No dataset metadata update/version history API, approval workflow, server-side file management, or artifact authorization/download policy. Current local references use `local://`; no upload endpoint. |
| Analytics | **PARTIAL** | `/analytics/research` returns aggregate metrics for the 30-day `readmit_30d` research artifact and evidence provenance. No 7-day results, calibration/threshold API, API-served confusion/error/SHAP artifacts, hospital-group metrics, or federation analytics. |
| Settings/profile | **PARTIAL** | `/auth/me` reads profile. `PATCH /users/{user_id}` can update user fields but requires `users:manage`; it is not a dedicated self-profile route. No password change/reset, session/device, preference, notification, security config/events or platform settings APIs. |
| Health | **PARTIAL** | `/health` and `/health/database` exist; no readiness/liveness separation, component checks beyond DB, or authenticated service diagnostics. Database health returns `503` on failure. |

## Later integrations (not Phase 0/1)

- Production Flower/FedAvg orchestration, real hospital clients, secure aggregation, and training-round telemetry.
- Differential privacy or privacy guarantees beyond the current prototype. Federated learning alone is not a privacy guarantee.
- Clinical prediction, patient-level alerting, diagnosis, or treatment support. These are outside scope.
- Model deployment/serving and production monitoring.

