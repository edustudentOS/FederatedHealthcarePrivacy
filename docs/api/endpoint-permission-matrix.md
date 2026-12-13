# FastAPI Endpoint and Permission Matrix

Source: `docs/api/openapi.json` generated from `backend.app.main:app` using FastAPI's `app.openapi()` on 2026-12-01, plus dependency and handler inspection in `backend/app/api/`.

**OpenAPI response codes** below are exactly those currently declared in the generated schema. Most route handlers do not declare their runtime `401`, `403`, `404`, `409`, or `503` responses in OpenAPI; source-level errors are summarized after the table. Bearer authentication is represented by `HTTPBearer` in OpenAPI. `login`, `refresh`, and `logout` authenticate through their request bodies and have no bearer scheme.

| Method | Endpoint | Operation ID | Request DTO / parameters | Response DTO | Authentication / effective permission | Hospital scope | OpenAPI status codes |
|---|---|---|---|---|---|---|---|
| GET | `/` | `root__get` | — | Object: `message` | Public | Global | 200 |
| GET | `/health` | `health_check_health_get` | — | Object: `status`, `service` | Public | Global | 200 |
| GET | `/health/database` | `database_health_health_database_get` | — | Object: `status`, `database` | Public | Global | 200 (source can return 503) |
| GET | `/api/v1/rbac-test` | `rbac_test_api_v1_rbac_test_get` | — | Object: `message`, `user_id`, `permission` | Bearer + `analytics:read` | Any authenticated user with permission | 200 |
| GET | `/api/v1/hospitals/{hospital_id}/access-check` | `hospital_access_check_api_v1_hospitals__hospital_id__access_check_get` | Path `hospital_id: UUID` | Object: message and requested/user hospital IDs | Bearer + `require_hospital_access`; own hospital or `platform:manage` | Own hospital or platform admin | 200, 422 |
| POST | `/api/v1/auth/login` | `login_api_v1_auth_login_post` | `LoginRequest` | `TokenResponse` | Public; validates credentials and active user/hospital | User's assigned hospital | 200, 422 |
| POST | `/api/v1/auth/refresh` | `refresh_api_v1_auth_refresh_post` | `RefreshRequest` | `TokenResponse` | Public bearer-wise; refresh token body must be valid, active and unexpired | Token owner’s hospital | 200, 422 |
| POST | `/api/v1/auth/logout` | `logout_api_v1_auth_logout_post` | `LogoutRequest` | Object: `message` | Public bearer-wise; refresh token body must be valid and revocable | Token owner’s hospital | 200, 422 |
| GET | `/api/v1/auth/me` | `get_me_api_v1_auth_me_get` | Bearer header | `UserProfileResponse` | Bearer; authenticated active user | Current user | 200 |
| GET | `/api/v1/hospitals` | `list_hospitals_api_v1_hospitals_get` | — | `list[HospitalResponse]` | Bearer + `platform:manage` | Platform-wide | 200 |
| POST | `/api/v1/hospitals` | `create_hospital_api_v1_hospitals_post` | `HospitalCreate` | `HospitalResponse` | Bearer + `platform:manage` | Creates platform organization | 201, 422 |
| GET | `/api/v1/hospitals/{hospital_id}` | `get_hospital_api_v1_hospitals__hospital_id__get` | Path `hospital_id: UUID` | `HospitalResponse` | Bearer + `require_hospital_access`; own hospital or platform admin | Hospital-scoped | 200, 422 |
| PATCH | `/api/v1/hospitals/{hospital_id}` | `update_hospital_api_v1_hospitals__hospital_id__patch` | Path UUID; `HospitalUpdate` | `HospitalResponse` | Bearer + `platform:manage` | Platform-wide admin action | 200, 422 |
| PATCH | `/api/v1/hospitals/{hospital_id}/status` | `update_hospital_status_api_v1_hospitals__hospital_id__status_patch` | Path UUID; `HospitalStatusUpdate` | `HospitalResponse` | Bearer + `platform:manage` | Platform-wide admin action | 200, 422 |
| POST | `/api/v1/users` | `create_user_api_v1_users_post` | `UserCreate` | `UserWithRolesResponse` | Bearer + `users:manage` and `roles:assign_hospital`; server restricts roles and target hospital | Hospital admin: own hospital; platform admin: selected active hospital. Platform role assignment is rejected. | 201, 422 |
| GET | `/api/v1/users` | `list_users_api_v1_users_get` | Query `hospital_id?: UUID` | `list[UserWithRolesResponse]` | Bearer + `users:manage` | Hospital admin: own hospital, platform users omitted. Platform admin: selected hospital if ID supplied; without it, caller's hospital only. | 200, 422 |
| GET | `/api/v1/users/summary` | `get_user_summary_api_v1_users_summary_get` | — | Object: totals, active/inactive/unassigned, role distribution, scope | Bearer + `users:manage` | Platform admin: all users; other authorized users: own hospital | 200 |
| GET | `/api/v1/users/{user_id}` | `get_user_api_v1_users__user_id__get` | Path `user_id: UUID` | `UserWithRolesResponse` | Bearer + `users:manage` | Platform admin: any; others: own hospital and excludes platform-scope users | 200, 422 |
| PATCH | `/api/v1/users/{user_id}` | `update_user_api_v1_users__user_id__patch` | Path UUID; `UserUpdate` | `UserWithRolesResponse` | Bearer + `users:manage` | Same target isolation as user detail. DTO updates name, email, active state; it cannot assign roles. | 200, 422 |
| GET | `/api/v1/roles` | `list_roles_and_permissions_api_v1_roles_get` | — | Object: `items[{name, scope, description, permissions[]}]` | Bearer + `users:manage` | Platform admin: all roles; other users: hospital-scoped roles | 200 |
| GET | `/api/v1/research/summary` | `research_summary_api_v1_research_summary_get` | — | Object: research context/counts/statuses/reference artifact | Bearer + `analytics:read` | Platform-wide for platform admin; otherwise current hospital for DB counts. Static aggregate artifact is shared and not hospital-filtered. | 200 |
| GET | `/api/v1/research/datasets` | `list_research_datasets_api_v1_research_datasets_get` | — | `list[ResearchDatasetResponse]` | Bearer + `analytics:read` | Platform admin: all; others: own hospital | 200 |
| POST | `/api/v1/research/datasets` | `register_research_dataset_api_v1_research_datasets_post` | `ResearchDatasetCreate` | `ResearchDatasetResponse` | Bearer + `research:manage` | Own hospital unless platform admin. Metadata only; artifact reference must be `local://`. | 201, 422 |
| GET | `/api/v1/research/datasets/{dataset_id}` | `get_research_dataset_api_v1_research_datasets__dataset_id__get` | Path `dataset_id: UUID` | `ResearchDatasetResponse` | Bearer + `analytics:read` | Own hospital unless platform admin | 200, 422 |
| POST | `/api/v1/research/datasets/{dataset_id}/validate` | `validate_research_dataset_metadata_api_v1_research_datasets__dataset_id__validate_post` | Path `dataset_id: UUID` | Object: metadata validation status/checks | Bearer + `research:manage` | Own hospital unless platform admin | 200, 422 |
| GET | `/api/v1/research/experiments` | `list_research_experiments_api_v1_research_experiments_get` | — | `list[ResearchExperimentResponse]` | Bearer + `analytics:read` | Platform admin: all; others: own hospital | 200 |
| POST | `/api/v1/research/experiments` | `create_research_experiment_draft_api_v1_research_experiments_post` | `ResearchExperimentCreate` | `ResearchExperimentResponse` | Bearer + `research:manage`; selected dataset must pass metadata validation | Experiment inherits the dataset hospital; non-platform users cannot cross hospital scope | 201, 422 |
| GET | `/api/v1/research/experiments/{experiment_id}` | `get_research_experiment_api_v1_research_experiments__experiment_id__get` | Path `experiment_id: UUID` | `ResearchExperimentResponse` | Bearer + `analytics:read` | Own hospital unless platform admin | 200, 422 |
| GET | `/api/v1/research/experiments/{experiment_id}/metrics` | `get_research_experiment_metrics_api_v1_research_experiments__experiment_id__metrics_get` | Path `experiment_id: UUID` | Object: ID, status, metrics, message | Bearer + `analytics:read` | Own hospital unless platform admin | 200, 422 |
| POST | `/api/v1/research/experiments/{experiment_id}/cancel` | `cancel_research_experiment_api_v1_research_experiments__experiment_id__cancel_post` | Path `experiment_id: UUID` | Experiment object | Bearer + `research:manage`; only `DRAFT` can be cancelled | Own hospital unless platform admin | 200, 422 |
| GET | `/api/v1/analytics/research` | `research_analytics_api_v1_analytics_research_get` | — | Object: target/horizon/population/protocol/models/provenance | Bearer + `analytics:read` | Authenticated research aggregate; artifact itself is not tenant-filtered | 200 |
| GET | `/api/v1/audit-logs` | `list_audit_logs_api_v1_audit_logs_get` | Query: `page`, `page_size` (1–100), `action`, `resource_type`, `resource_id`, `status`, `actor_user_id`, `start_date`, `end_date`, `hospital_id` | `AuditLogListResponse` | Bearer + `audit:read` | Non-platform users are forced to own hospital; platform admins may filter hospital | 200, 422 |

## DTO summary from OpenAPI

- `LoginRequest`: email and password. `TokenResponse`: access token, refresh token, token type.
- `HospitalCreate`, `HospitalUpdate`, `HospitalStatusUpdate`; `HospitalResponse` has ID, name, code, active status and creation time.
- `UserCreate`, `UserUpdate`; `UserWithRolesResponse` includes ID, hospital ID, name, email, active state, creation time and role names. No password hash or last-login field is returned.
- `UserProfileResponse` extends user identity with roles and permissions.
- `ResearchDatasetCreate`/`ResearchDatasetResponse` carry metadata and a local artifact reference, not uploaded data.
- `ResearchExperimentCreate`/`ResearchExperimentResponse` carry model architecture, target horizon, evaluation protocol, parameter configuration, status and optional metrics.
- `AuditLogListResponse` includes total, page, page size and immutable event records.

## Source-level runtime responses not fully declared in OpenAPI

Protected routes can return `401` for absent/invalid/expired access tokens and `403` for permission or hospital-scope denial. Handlers additionally return `404` for missing records, `409` for duplicate/conflicting state, `400`/`413` for selected research validation conditions, and `503` for database health failure. Exact endpoint-specific branches are in the handler source; these should be made explicit in a future OpenAPI error-schema pass.

