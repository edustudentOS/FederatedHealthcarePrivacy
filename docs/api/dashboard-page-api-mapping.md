# Dashboard Page to API Mapping

API base path: `/api/v1`. Permission checks and hospital isolation are enforced by FastAPI; React guards only shape navigation and actions. `IMPLEMENTED` means the needed backend capability exists for the described UI. `PARTIAL` means some data/actions exist but a requested section is not backed by a complete contract. `MISSING` means no production API exists.

All pages must provide loading, empty, error, and 401/403 states. Never replace unavailable data with mock metrics. The attached HTML is a visual prototype, not a data source.

## 1. Overview — PARTIAL

- **Purpose:** quick view of platform/hospital administration and research state.
- **Existing APIs:** `GET /health`, `/health/database`; `GET /hospitals` (platform) or `/hospitals/{hospital_id}` (own scope); `GET /users/summary`; `GET /audit-logs`; `GET /research/summary`, `/research/datasets`, `/research/experiments`, `/analytics/research`.
- **DTOs:** `HospitalResponse`, user summary object, `AuditLogListResponse`, research summary and analytics objects, experiment/dataset responses.
- **Permissions/scope:** API and database health are currently public. Hospital list requires `platform:manage`; hospital detail is own hospital or platform admin. User summary requires `users:manage`. Audit requires `audit:read`. Research requires `analytics:read` and is platform/hospital scoped except static aggregate artifacts.
- **Missing:** overview aggregate, federation rounds/clients, model registry summaries, notification feed, historical KPI deltas.
- **States:** empty counts may be real zero only after successful API response; failed/unimplemented calls render unavailable. Show role-scope label on all scoped summaries.

## 2. Hospitals — PARTIAL

- **Purpose:** list, register, inspect, edit and activate/deactivate participating organizations.
- **Existing APIs:** `GET/POST /hospitals`, `GET /hospitals/{hospital_id}`, `PATCH /hospitals/{hospital_id}`, `PATCH /hospitals/{hospital_id}/status`.
- **DTOs:** `HospitalCreate`, `HospitalUpdate`, `HospitalStatusUpdate`, `HospitalResponse`.
- **Permissions/scope:** listing, registration, edits and status changes require `platform:manage`; detail is own hospital or platform admin.
- **Missing:** server-side search/pagination; contact/address fields; user count; federation connection, heartbeat, last active, and connection history.
- **States/actions:** confirm status change; show duplicate-code/validation errors; no deletion action (deactivate instead). Hospital admins see own organization only.

## 3. Users and Roles — PARTIAL

- **Purpose:** inspect users, create accounts, update profile/status, and inspect configured role definitions.
- **Existing APIs:** `GET /users`, `/users/summary`, `/users/{user_id}`, `POST /users`, `PATCH /users/{user_id}`, `GET /roles`.
- **DTOs:** `UserCreate`, `UserUpdate`, `UserWithRolesResponse`; user summary object; role list object.
- **Permissions/scope:** user routes require `users:manage`; creation additionally requires `roles:assign_hospital`. Hospital admins are scoped to their hospital and cannot manage platform-scope users or assign `HOSPITAL_ADMIN`; platform admins can target active hospitals. Role list returns all roles to platform admins and hospital-scope roles to others.
- **Missing:** pagination/search/filters; user last-login and activity API; password reset/invitation; role assignment/revocation API; platform-wide list mode for `GET /users`.
- **States/actions:** never expose password hashes; password submitted only to create API. Disable password reset and role mutation until backend exists. Handle duplicate email (`409`), invalid data (`422`) and denied scope (`403`).

## 4. Federation — MISSING

- **Purpose:** distinguish hospital account status from production federation-client readiness and connectivity.
- **Existing APIs:** none. Seeded permissions `federation:manage` and `federated_metrics:read` do not constitute service endpoints.
- **Missing:** configuration versions, client registration, heartbeat, auth/connection health, event history, client software version, rounds and failures.
- **States:** always show “Not connected / Not implemented” until APIs return verifiable records. Keep the Flower simulation clearly labeled as simulated and separate.

## 5. Training and Experiments — PARTIAL

- **Purpose:** define and inspect reproducible experiment drafts and their evidence.
- **Existing APIs:** `GET /research/experiments`, `GET /research/experiments/{id}`, `GET /research/experiments/{id}/metrics`, `POST /research/experiments`, `POST /research/experiments/{id}/cancel`; datasets via `GET /research/datasets` and detail.
- **DTOs:** `ResearchExperimentCreate`, `ResearchExperimentResponse`, `ResearchDatasetResponse`.
- **Permissions/scope:** reads require `analytics:read`; create/cancel require `research:manage`. Records are scoped to the user's hospital unless platform admin. Create requires a metadata-validated dataset; horizons are `7d`/`30d`; parameter config is checked for patient-data-like fields. Only drafts can be cancelled.
- **Missing:** training start/executor, progress, run status telemetry, round-level metrics/errors, and comparison endpoint.
- **States:** show DRAFT/CANCELLED or returned status only; do not show simulated progress or claim a draft has trained.

## 6. Model Registry — MISSING

- **Purpose:** track immutable model versions, provenance, validation, review, approvals and intended use.
- **Existing APIs:** no model registry routes. `/analytics/research` model metrics are not model records.
- **Missing:** list/detail/register/version/review/approval APIs, provenance, evaluation evidence and monitoring state.
- **States:** “Not implemented”; do not turn metric rows into registered models. Research-only status must remain explicit.

## 7. Analytics — PARTIAL

- **Purpose:** display evidence for the 30-day `readmit_30d` research task.
- **Existing APIs:** `GET /analytics/research`, `GET /research/summary`, and experiment list/metrics endpoints.
- **DTOs:** analytics and research summary objects, `ResearchExperimentResponse` and metrics object.
- **Permissions/scope:** `analytics:read`; research DB records follow hospital scope. The aggregate artifact returned by analytics is not hospital filtered and identifies its source and grouped OOF protocol.
- **Missing:** 7-day metrics, calibration/threshold API, confusion matrix/prediction error/SHAP artifact APIs, group/hospital breakdown, federation metrics, longitudinal metrics.
- **States:** display evaluation horizon, population, split/protocol and source. Keep OOF, held-out test and federated evidence separate. Never provide patient-level prediction views from the admin dashboard.

## 8. Research Workspace — PARTIAL

- **Purpose:** central entry point for diabetes readmission research, metadata and experiment records.
- **Existing APIs:** `GET /research/summary`, `/research/datasets`, `/research/experiments`, `/analytics/research`; dataset detail and experiment detail/metrics.
- **Permissions/scope:** `analytics:read`; hospital-scoped records except platform admin. Research summary context is diabetes readmission with horizons from backend. Reference metric artifact is explicitly unlinked to an experiment and not clinical validation.
- **Missing:** workspace-specific aggregation, version history, preprocessing records, approval state, and research audit feed.
- **States:** distinguish registered records from local research artifacts; no upload/download of patient data.

## 9. Audit Logs — PARTIAL

- **Purpose:** immutable, read-only audit history with filters and pagination.
- **Existing API:** `GET /audit-logs`.
- **DTO:** `AuditLogListResponse` and `AuditLogResponse`.
- **Permissions/scope:** `audit:read`; non-platform users are forced to their hospital. Platform admins may filter by hospital. Available query filters include dates, action, resource type/ID, result, actor ID and hospital.
- **Missing:** export API/export audit action, actor names and event aggregate endpoint.
- **States:** empty if response total is zero; no edit/delete controls. API caps page size at 100.

## 10. Settings — PARTIAL

- **Purpose:** inspect current profile/security state and provide only supported settings actions.
- **Existing APIs:** `GET /auth/me`; `PATCH /users/{user_id}` can update name/email/status but requires `users:manage`.
- **DTOs:** `UserProfileResponse`, `UserUpdate`.
- **Permissions/scope:** `/me` is authenticated. Profile update is not a dedicated self-service route; server scope rules apply.
- **Missing:** self-profile update endpoint, change/reset password, session/device management, preferences, notification controls, security configuration/events and platform settings.
- **States:** read-only placeholders for missing APIs; never display token values, password material or secrets.

## Preserved legacy research workflow

The recovered Streamlit dashboard has its own local `results/`-file views: model performance comparison, confusion matrix, error analysis, SHAP explainability, and privacy/methodology. Preserve these capabilities as Research/Analytics views in the React migration. Do not expose local files to React directly; any result needed in the browser must be reviewed for row-level data and served through an authorized backend contract.

