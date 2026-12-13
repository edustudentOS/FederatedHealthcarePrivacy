# Phase 6 — Test Readiness Report

**Stage completed:** 1 — repository and test-readiness inspection.

**Stage status:** Inspection only. No app source, tests, migrations, or environment configuration were changed. Test suites were not run in this stage; Stage 2 requires approval per the Phase 6 sequence.

## Executive summary

This checkout is an early baseline rather than the complete multi-phase platform described in the Phase 6 request. It contains Phase 1 administration screens, FastAPI auth/admin/research-metadata/audit routes, and local research/Flower scripts. The Phase 3 Research Workspace, Phase 4 persisted federated operations, and Phase 5 model registry/review modules are documented as missing in earlier inspection reports and remain absent from the current API/model/frontend trees. Therefore workflows B–E in the requested full integration plan cannot be executed end to end in this checkout.

The current automated suite is small: **17 backend test functions** across authentication, RBAC, tenant isolation and audit logs, plus **2 frontend UI assertions** in one component test. There are no current research project, Flower operations, model management, deployment, or cross-module integration tests. Prior test reports are historical only; this phase has not run the current suite yet.

**Critical test-safety issue:** the backend session fixture calls `Base.metadata.create_all()` and `Base.metadata.drop_all()` on a database selected by changing the configured database name to `healthcare_test_db`. It may delete tables/data in that database after a test session. Do not execute it until the user confirms that this specific database is disposable or an isolated empty test database is configured.

## 1. Checkout and repository state

- Branch: `main`, tracking `origin/main`.
- Recent commits: `85ce5cf` initial backup, `cb874d7` documentation update, `42bb785` initial commit. Current Phase 1/backend additions remain uncommitted/untracked.
- The worktree has modifications to `.gitignore`, `README.md`, backend config/database/main/model-package files and root requirements, and numerous untracked backend, frontend, migration, test, dashboard and documentation files. Any repair must preserve all of them.
- Local `.env` and `backend/.env` exist but are ignored; their values were not read or included in this report. Never print them or commit them.
- Backend structure: `backend/app/api/v1` routes for auth, hospitals, users, roles, research, analytics, audit logs; SQLAlchemy models and schemas; `backend/migrations`; `backend/tests`.
- Frontend structure: React + TypeScript + Vite app with login, overview, hospitals, users, roles, audit, shared UI/auth/API/layout components. Only `frontend/src/components/Ui.test.tsx` is an automated UI test file.
- No Dockerfile, compose manifest, deployment workflow, or startup script was found by repository inventory. README provides local setup commands.

## 2. Current test coverage inventory

### Backend

`backend/pytest.ini` selects `tests/` and `test_*.py`. The current suite contains 17 test functions:

| Test file | Count | Coverage visible from test names/source |
|---|---:|---|
| `test_auth.py` | 6 | Successful/invalid login, route existence, refresh rotation, reuse of revoked refresh token, logout revocation |
| `test_rbac.py` | 3 | Audit read permission allow/deny and unauthenticated denial |
| `test_tenant_isolation.py` | 4 | Hospital user/detail isolation, cross-hospital update denial, own-hospital user listing |
| `test_audit_logs.py` | 4 | Own-hospital logs, cross-hospital denial, filter bypass prevention, platform admin view |
| **Total** | **17** | Focused API tests; no full administration CRUD matrix or later-phase integration |

Missing current backend test coverage includes inactive-account login, malformed/expired access token specifics, all hospital/user writes and privilege escalation, project/access/version/preprocessing workflows, any Flower client/heartbeat/run/round behavior, model provenance and approval, migration upgrade paths, API OpenAPI freshness, performance, and clean deployment startup.

### Frontend

- `frontend/package.json` provides `npm test` (Vitest) and `npm run build`.
- One test file contains 2 assertions: empty-state rendering and active/inactive badge display.
- No tests cover login/logout, session restoration/refresh, protected routes, navigation permissions, actual feature pages, data fetching/cache invalidation, form submission, 401/403, filtering/pagination, responsive layout, or any Phase 3–5 flows.
- No Playwright/E2E configuration or test suite exists.

### Historical test results (not treated as current)

`docs/PHASE_1_TEST_REPORT.md` records that at that time all 17 backend tests errored at fixture setup due PostgreSQL socket access (`WinError 10013`); no application assertion ran. npm dependency installation failed during DNS resolution, so build and Vitest could not start. This is historical context, not a result for the current checkout. The Phase 6 tests have not yet been executed.

## 3. API and integration readiness

The FastAPI app currently registers auth, hospitals, users, roles, research, analytics and audit routers. Root routes include `/health` and `/health/database`. `docs/api/openapi.json` is a checked-in schema snapshot; this inspection did not regenerate it from the live app or compare the live runtime contract.

There are no route registrations or source modules for the Phase 3 project workspace, Phase 4 federation clients/training runs, or Phase 5 model registry/review. The existing research router covers hospital-scoped datasets and experiment drafts only. Thus the requested project → dataset version → experiment → Flower run → model version → evaluation → approval workflow has missing API and database links.

API integration risks:

- OpenAPI can be stale relative to current source; live generation and operation/schema comparison are not verified.
- Frontend DTO types are handwritten; generated `openapi-typescript` command exists but no generated output was found in the frontend inventory.
- No API integration tests exist for cross-module relationships or frontend/backend workflows.
- No pagination/filters are available for many current list APIs; large audit-list performance is unverified.
- No model artifact storage/access contract exists; local file artifacts must not be exposed as registry records.
- Research/experiment metrics are not linked to immutable model versions or federated runs.

### Proposed operational lifecycle supplied for this phase

The expected system workflow is:

1. **Platform setup:** `SUPER_ADMIN` configures the platform and registers hospitals.
2. **Hospital onboarding:** hospital administrators receive accounts, configure their organization, and assign authorised users.
3. **Federation connection:** hospital IT configures a local client and establishes an authenticated, encrypted connection.
4. **Research configuration:** a researcher selects an approved experiment configuration, model, dataset requirements, and evaluation protocol.
5. **Federated training:** a coordinator distributes configuration, hospitals train locally, and only authorised model updates are returned.
6. **Aggregation and evaluation:** the server aggregates updates and records round results; evaluation uses a defined protocol and appropriate data.
7. **Model review:** a researcher reviews performance, limitations, validation evidence, and model version.
8. **Approval and monitoring:** an authorised reviewer approves or rejects a candidate for its intended research/deployment stage; approved versions are monitored.

This is the target lifecycle, not evidence that the workflow currently runs. In the inspected code, only parts of stages 1–2 and research metadata in stage 4 are represented. The client connection, training coordinator, round evaluation, model/version registry, review, approval, and monitoring stages are missing. “Approved” must remain scoped to its stated stage and must not be presented as clinical or deployment authorization without a separately verified approval policy.

## 4. Authentication and session handling

Source inspection found:

- Password hashing uses `pwdlib` recommended Argon2 configuration; helper rejects short passwords.
- Access JWTs are bearer tokens. Refresh tokens are random, stored as SHA-256 hashes, rotated under a row lock and revocable. Existing tests cover rotation/reuse/logout, but not malformed/expired access tokens or inactive-account rejection.
- Login currently checks credentials and user active status in the auth router; dedicated inactive-account test is missing.
- Frontend keeps access/refresh tokens in memory, requests `/auth/me` after login, and clears query cache/session on logout. On 401 it coalesces refresh requests, rotates once, retries a request once, then clears session on failure.
- Frontend logout clears local state before the server revoke request completes; if server logout fails, the client is signed out locally but revocation may not have occurred. Needs a targeted integration test/review.
- README states logout revokes refresh token, while already-issued access tokens remain usable until expiry. There is no HttpOnly-cookie flow or CORS middleware in current source.
- Refresh token stays in memory (not persistent storage); browser reload requires login again per README.

Security test gaps include expiration and malformed tokens, refresh concurrency/reuse behavior under actual PostgreSQL, inactive accounts, revoked access semantics, and secret/log redaction verification.

## 5. RBAC, tenant isolation and audit

- FastAPI dependencies resolve users and permissions from database-backed RBAC. Existing direct API tests cover some audit permission and hospital scoping.
- No project-level membership exists, so requested project owner/researcher/reviewer/viewer matrix cannot be verified.
- No federation or model granular permissions/routes exist, so corresponding negative/privilege-escalation tests cannot run.
- Audit logs use an append-only audit service and a PostgreSQL trigger that rejects updates/deletes. Existing listing/filter tenant tests exist. Trigger behavior, transaction atomicity on all operations, and sensitive metadata redaction lack a full migration/integration test.
- Test fixtures use `Base.metadata.create_all/drop_all`, bypassing Alembic upgrade behavior and potentially failing to reproduce migration-only triggers/grants.

## 6. Database and migration readiness

- Alembic revisions are present for hospitals/users, RBAC/scope, refresh tokens, audit table/immutability, research metadata, and runtime table grants.
- The current revision ancestry appears linear based on migration metadata; no migration was applied or heads/history checked against a running PostgreSQL instance in this stage.
- No tests create an empty database and apply every migration, upgrade an existing database, inspect constraints, or verify rollback behavior.
- `backend/migrations/env.py` loads migration credentials through Settings and renders the migration URL with password visible to the migration engine. Ensure command output/logging is reviewed so no URL is emitted; migration secret values were not inspected.
- Migration safety is unverified because the PostgreSQL service and schema state have not been inspected in this phase.
- The test DB fixture's destructive `drop_all()` is a blocker until the target test database is confirmed disposable.

## 7. Configuration and deployment gaps

- Backend Settings require DB user/password/name, migration DB user/password and JWT secret. They load `.env` relative to current working directory; README instructs starting from `backend/`.
- Vite dev server is bound to `127.0.0.1:5173` and proxies `/api` and `/health` to `127.0.0.1:8000` unless `API_PROXY_TARGET` is set. Browser API path defaults to `/api/v1`.
- No CORS middleware is configured; local development relies on same-origin Vite proxy. Production same-origin reverse proxy is described but no concrete reverse proxy/container deployment config exists.
- Health endpoints exist, including DB health, but health behavior has not been exercised against a live service.
- No Docker or deployment manifests, production static-serving config, CI workflow, dependency lockfile, or clean-environment startup script were found.
- Environment files are ignored; verify future commit staging continues to exclude secrets without displaying their values.
- README startup commands and setup instructions exist, but current service startup, migrations, React production build, and clean-environment run were not verified.

## 8. Severity-ranked risks and missing coverage

| Severity | Finding | Why it matters |
|---|---|---|
| **Critical** | Backend fixture drops all mapped tables in `healthcare_test_db` after test session | Could delete existing test DB data; test execution is unsafe until database is confirmed disposable/isolated |
| **High** | Requested Phase 3–5 modules and their integration APIs/models are absent | Full end-to-end research-to-model-approval workflow cannot be tested or honestly marked complete |
| **High** | Current coverage is narrow (17 backend functions, 2 frontend assertions) | Major auth/RBAC/UI/migration/integration regressions can escape detection |
| **High** | No migration upgrade/fresh database verification | Schema creation, trigger/grant continuity and upgrades are unknown |
| **High** | Production deployment path is documentation-only, no container/reverse proxy/CI config | Cannot verify production startup, static delivery, environment injection, or proxy headers |
| **Medium** | OpenAPI snapshot and frontend DTO alignment not currently verified | Contract drift may require runtime workarounds or break screens |
| **Medium** | Frontend auth refresh/logout paths lack automated tests | Session expiry, revocation, and transient API failure handling may regress |
| **Medium** | No performance/reliability or load test setup | Large audit lists, repeated polling, and query efficiency are unmeasured |
| **Low** | Frontend coverage for simple shared UI components exists but only two assertions | Shared loading/empty/error/access-denied states are not comprehensively exercised |

## 9. Phase 6 sequence and current gate

Stage 1 inspection is complete. The following work remains unstarted:

2. Backend baseline execution.
3. Backend defect repair.
4. Frontend baseline execution.
5. Frontend defect repair.
6. Permission/tenant verification.
7. API integration tests.
8. End-to-end workflow (blocked by missing upstream modules).
9. Migration verification.
10. Security/privacy verification.
11. Performance/reliability checks.
12. Deployment verification.
13. Final verification report.

Per the Phase 6 instruction to stop after each major stage, the next step is approval to proceed to Stage 2. Before running `pytest`, confirm that `healthcare_test_db` contains no data that must be preserved, or approve configuring an isolated empty test database.

## Addendum — focused frontend startup repair

After the initial readiness report, the user supplied the actual Vite startup failure. A focused correction was made to the existing frontend setup:

- `frontend/vite.config.ts` now imports `loadEnv` from `vite` while retaining Vitest's `defineConfig`, and uses the Vite root relative to the frontend working directory.
- TypeScript issues exposed by the first build were corrected: hospital query data now consistently resolves to a list, unused/missing icon imports were fixed, ES2020-compatible regex replacements replaced `replaceAll`, and Vite's client types were declared.
- No dependency versions or lockfile entries were changed. The supplied `npm audit` report still lists 9 advisories (4 moderate, 3 high, 2 critical); its suggested `--force` path upgrades Vite, Vitest, React Router and Zod across major versions. That upgrade was not applied.

Checks actually run from `frontend/`:

| Command | Result |
|---|---|
| `npm test` | Passed: 1 test file, 2 tests. |
| `npm run build` | Passed: TypeScript and Vite production build completed. Vite warned that the generated JS chunk is 741.56 kB (gzip 211.48 kB), above its 500 kB advisory threshold. |
| `npm run dev -- --host 127.0.0.1` | Passed startup: Vite reported ready at `http://127.0.0.1:5173/`; the temporary server was stopped after verification. |

These are focused frontend checks for the supplied startup defect, not completion of Phase 6 Stage 4 or full platform verification. Backend tests remain unrun pending confirmation that the fixture's `healthcare_test_db` can be safely dropped. The npm audit advisories and bundle-size warning remain open.
