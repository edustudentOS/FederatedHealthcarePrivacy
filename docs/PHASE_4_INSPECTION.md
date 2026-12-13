# Phase 4 — Repository Inspection and Flower Integration Design

**Status:** Inspection and design only. No application code, database schema, migrations, or existing files were changed for Phase 4.

**Checkout inspected:** `main`, tracking `origin/main`.

## Executive summary

The repository contains a working-in-intent FastAPI administration/research backend, the Phase 1 React shell, research metadata APIs, and a local Flower simulation prototype. It does **not** contain the Phase 2 full administration scope or the Phase 3 Research Workspace described in the project plan. Federation clients, production service authentication, connectivity events, experiment execution, training-run persistence, and federation monitoring APIs are also absent.

The Flower code currently uses the legacy `start_server` / `start_client` compatibility APIs. The pinned and locally installed Flower distribution is `1.42.0`, whose compatibility APIs are deprecated; its Flower App/SuperLink/SuperNode and Control API paths are a distinct architecture that has not been integrated into this repository. The current simulation cannot be treated as production federation orchestration.

**Recommendation:** NO-GO for implementing the requested full Phase 4 as if Phase 2/3 and production Flower infrastructure already existed. GO for a separately approved, staged foundation after the Research Workspace dependency and deployment topology are resolved. The detailed proposal below is not implementation approval.

## 1. Checkout and change safety

- Current branch: `main`, tracking `origin/main`.
- Working tree is already substantially dirty. It includes modified `.gitignore`, `README.md`, `backend/app/core/config.py`, `backend/app/database.py`, `backend/app/main.py`, `backend/app/models/__init__.py`, and `requirements.txt`, plus many untracked backend, dashboard, docs, migration, test, and frontend files.
- The current Phase 1/administration work appears uncommitted. There are no Phase 2/3 commits in the inspected history beyond the initial repository/backup commits.
- No existing files were overwritten. This report is a new documentation file.
- The project `.venv` contains Flower 1.42.0 package source and distribution metadata. Its `Scripts/python.exe` launcher was unavailable and the global Python cannot import Flower. Runtime interoperability and tests could therefore not be executed during this inspection.

## 2. Repository inventory and phase status

### Present

- `backend/app`: FastAPI application, API dependencies, auth/security/token services, Pydantic schemas, SQLAlchemy models, and routers for auth, hospitals, users, roles, research, analytics, and audit logs.
- `backend/migrations`: existing Alembic migrations for hospitals/users, refresh tokens, RBAC, immutable audit logs, research datasets/experiments, and runtime grants.
- `frontend/src`: React + TypeScript + Vite administration shell and pages for Overview, Hospitals, Users, Roles, and Audit Logs. It has existing API/auth integration and a light main content area with navy navigation.
- `server/federated_server.py` and `clients/federated_client.py`: legacy local Flower simulation.
- `data/` and `results/`: local/ignored research inputs and generated Flower/evaluation artifacts. These artifacts have no database run registry or reliable linkage to an experiment/audit event.
- `dashboard/`: retained legacy Streamlit dashboard files, including `app_backup.py`; status is not verified in this step because the relevant environment could not be run.

### Missing / incomplete phase dependencies

- Phase 2: five administration features are only partially represented by Phase 1 pages/APIs. This inspection does not establish completion of all Phase 2 requirements.
- Phase 3: `docs/PHASE_3_INSPECTION.md` exists, but no React Research Workspace or project/member/access model is present. Backend research supports hospital-scoped dataset metadata and experiment drafts, not full research projects, assets/versions, preprocessing history, or project membership/access control.
- Phase 4: no federation client, heartbeat, connection event, experiment-client, training-run, training-round, client-result, or federated-metric model/router exists. No production Flower runtime topology or service credential enrollment exists.
- Model registry and artifact lifecycle are not implemented as a central operational API. Local files are not a registry.

## 3. Current backend contracts and security

The FastAPI application registers routers for auth, hospitals, users, roles, research, analytics, and audit logs. The proposed `/api/v1/federation/*`, `/api/v1/experiments/*`, `/api/v1/training-runs/*`, and `/api/v1/federated-metrics` contracts do not exist.

Existing research routes are under `/api/v1/research`:

| Current capability | Existing contract and behavior | Phase 4 relevance |
|---|---|---|
| Research summary | `GET /research/summary`; analytics permission; hospital-aware aggregates; optional local artifact summary is explicitly unlinked/unvalidated | Can provide existing research overview data, not live federation state |
| Dataset metadata list/register/detail | `GET/POST /research/datasets`, `GET /research/datasets/{id}`; tenant-scoped; metadata only; no raw file upload | Reuse as dataset metadata source; do not duplicate registry |
| Dataset metadata validation | `POST /research/datasets/{id}/validate`; validates metadata only and records that data contents were not inspected | Not a client readiness or clinical-validity signal |
| Experiment draft create/list/detail/cancel | `POST/GET /research/experiments`, `GET /research/experiments/{id}`, `POST /research/experiments/{id}/cancel`; hospital scope, 7d/30d horizon, cancel only for DRAFT; no execution | Reuse or evolve contract carefully; no execution/run relation today |

Research experiment records currently refer to a hospital, owner, and research dataset, but not a Phase 3 research project. Draft fields include model/configuration, target/horizon and evaluation protocol; status is limited to draft/cancelled, and metrics may exist as JSON. It is not a training executor.

Current role/permission seeding includes broad permissions such as `federation:manage`, `federated_metrics:read`, `research:manage`, `analytics:read`, `audit:read`, `system_config:manage`, and `platform:manage`. There are no fine-grained client, experiment, training, or monitoring permissions. `HOSPITAL_IT_ADMIN` currently has `federation:manage`; `DATA_ANALYST` has `research:manage` and `federated_metrics:read`; `SUPER_ADMIN` receives all seeded permissions. These existing grants must not be silently reinterpreted as Phase 4 authorization policy.

Human dashboard authentication uses the existing JWT flow. It is separate from any client/service identity. Existing audit logging is append-only with a database immutability trigger; reuse it for human administrative actions. New federation event history should be distinct operational records, with sensitive changes also written to audit logs.

## 4. Existing Flower components

### Server

`server/federated_server.py` creates `FedAvg` with `fraction_fit=1.0`, `fraction_evaluate=0.0`, `min_fit_clients=3`, `min_evaluate_clients=0`, and `min_available_clients=3`; runs 5 rounds at `127.0.0.1:8080` using `fl.server.start_server`. It is blocking, has no TLS/auth configuration, has no run ID/database persistence, and does not publish round lifecycle events to FastAPI.

### Client

`clients/federated_client.py` implements a `NumPyClient`, chooses `data/clients/hospital_{1,2,3}.csv` from a numeric CLI argument, performs a small logistic-regression-like local fit, and connects to `127.0.0.1:8080` using `fl.client.start_client`. It sends weights, `num_examples`, and empty fit metrics; evaluation returns loss/accuracy, but server-side federated evaluation is disabled. There is no hospital-bound authenticated identity, credential rotation/revocation, TLS configuration, heartbeat, or client event audit integration.

### Model/data protocol gaps

- The Flower demo learner is not demonstrated to match the central 30-day pipeline in `backend/readmission_model.py` (imputation, scaling, one-hot encoding, class weighting) or the grouped evaluation path. Feature alignment, schema evolution, missing-value semantics and model initialization need an explicit protocol.
- Existing dataset preparation uses `readmit_30d`; there is no verified distinct 7-day target/training path. The API accepting both horizon strings does not itself establish a valid 7-day model/data pipeline.
- `fraction_evaluate=0` means no federated aggregate evaluation is currently configured. The demo does not provide the requested persistent per-round metrics.
- The only implemented aggregation strategy verified is FedAvg. Other strategies must not be presented as selectable until implemented and tested.
- Local `results/flower_*.{npz,json,csv,txt}` have no immutable run lineage or vetted central artifact reference.

## 5. Flower 1.42 compatibility and run-control findings

The project requirements pin `flwr==1.42.0`; local installed distribution metadata/source also reports 1.42.0.

- Existing `flwr.compat.server.start_server` and `flwr.compat.client.start_client` are deprecated APIs in this version. The current prototype is a legacy simulation, not a Flower 1.42 deployment workflow.
- Flower 1.42 contains Flower App (`ServerApp`/`ClientApp`), SuperLink/SuperNode deployment components and `flower-superlink` / `flower-supernode` processes.
- The local Flower CLI source shows `flwr run` builds a Flower App bundle and submits a `StartRun` request through the SuperLink Control API. The `flwr stop` command sends `StopRun` through that Control API. Thus there is a run-control boundary to integrate, but no existing application-side integration or deployed SuperLink configuration in this repo.
- The current code has not been ported to a Flower App/FAB; there is no app config, runtime environment definition, deployment config, federation config, or Control API client configuration in the repository.
- Flower 1.42 SuperNode authentication offers automatic identity mode and CLI-managed key allowlisting. Automatic mode provides timestamp signing/replay protection but does not restrict connections to an allowlist; managed public-key authentication requires TLS. Flower’s documented TLS setup is TLS protected transport, not proof of mutual TLS. Therefore do not describe the proposed link as mTLS unless a separately implemented and tested mutual-auth layer is selected.
- The local Flower source inspection establishes CLI calls and API capability, not a working coordinator/client deployment. No Flower process was launched and no network/auth flow was tested.

Official, versioned references: [Flower 1.42 SuperNode authentication](https://flower.ai/docs/framework/1.42/en/how-to-authenticate-supernodes.html), [Flower 1.42 TLS connections](https://flower.ai/docs/framework/1.42/en/how-to-enable-tls-connections.html), and [Flower 1.42 network communication reference](https://flower.ai/docs/framework/1.42/en/ref-flower-network-communication.html).

## 6. Proposed integration design (not implemented)

### 6.1 Runtime topology

1. Keep FastAPI as the authenticated human dashboard API, authorization authority, and writer of administrative audit events.
2. Operate Flower SuperLink as a separately supervised service and one or more hospital-side SuperNodes/ClientApps in their hospital environments. Do not run long Flower work in FastAPI request handlers.
3. Convert the existing FedAvg demo into a Flower 1.42 Flower App/FAB and validate local simulation first. Preserve the legacy simulation scripts until parity and regression are verified.
4. Use TLS on coordinator/client paths. Keep human JWT separate from SuperNode identity. Prefer Flower CLI-managed public-key enrollment/allowlisting over its open automatic identity mode for an allowlisted deployment; keep private keys at the hospital, store public-key fingerprints/references centrally, and define disable/revoke/rotation operations. Document that Flower TLS is not mTLS by itself.
5. Treat a SuperNode process being registered, connected, healthy, available for a run, and successfully completing a round as distinct states. Persist only observed heartbeat/event data; never synthesize availability or latency.

### 6.2 Run submission and durable orchestration

- API validates experiment/project/data access, target horizon, model protocol, client authorizations/readiness, minimum clients, and caller permission, then stores a `CREATED`/`QUEUED` run and outbox/dispatch record in one transaction.
- A separately supervised worker claims queued records using PostgreSQL row locking/leases (for example `FOR UPDATE SKIP LOCKED`), records its attempt, and submits the approved Flower App/configuration via a supported Flower 1.42 Control API path. The worker persists the Flower run ID and maps Flower events/status back to the app run.
- Cancellation is a backend-authorized state transition and calls Flower StopRun only when the installed/deployed Flower API confirms support and the run has a Flower ID. Preserve run/round history on failure/cancel.
- Start with this Postgres-backed dispatch boundary; do not add Celery/Redis until measured throughput/recovery needs demonstrate PostgreSQL polling is insufficient. Verify crash recovery, lease expiry, idempotency, duplicate-run locking, and Flower/FastAPI state reconciliation before production use.
- An implementation spike must confirm the supported Control API client authentication, certificate/config handling, event/log retrieval, failure semantics, and SuperLink persistence before the production worker design is finalized. Avoid shelling out with untrusted, user-provided command arguments.

### 6.3 Existing data reuse and Phase 3 dependency

- Reuse `ResearchDataset` and `ResearchExperiment`; do not create parallel dataset or experiment registries.
- The complete Phase 3 `ResearchProject`, project membership, asset/version and access policy implementation is missing. Current experiments have no `project_id`. Phase 4 cannot truthfully satisfy “experiments reference existing research projects” until Phase 3 is implemented or an explicit temporary scope is approved. Do not silently create duplicate project tables or skip project permission checks.
- Preserve distinct `7d` and `30d` run definitions, but do not enable 7-day execution until a matching target, split/evaluation method, client feature contract, and tests exist. 30-day execution also requires aligning Flower client preprocessing/model representation with the authoritative research pipeline.
- Keep raw records and feature matrices at hospital clients. Do not centralize training files. Treat model updates, sample counts, aggregate metrics, logs, and artifacts as potentially sensitive. A federated architecture alone does not prove privacy; no secure aggregation or differential privacy is currently established.

### 6.4 Proposed persistence (subject to model review)

Reuse existing Hospital, User, ResearchDataset, ResearchExperiment, and AuditLog tables. Add only after schema/API review:

- `FederationClient`: hospital FK, stable client identifier/name, lifecycle state, public-key fingerprint/reference, versions, registration/disable metadata, timestamps; never plaintext credentials/private keys.
- `FederationClientEvent` / `ClientHeartbeat`: immutable observed event, timestamp, protocol/software versions, status, measured latency only if actually measured, sanitized error code; indexes by client and time.
- `ExperimentClient`: explicit experiment/client authorization/participation association with audit provenance, constrained by hospital and research access.
- `TrainingRun`: FK to existing experiment, creator, lifecycle status, Flower run identifier, effective config/version reference, round counts, timestamps, bounded sanitized failure summary, opaque artifact reference; unique active-run constraint/idempotency key.
- `TrainingRound`: FK/run number, state, actual times, aggregate status, observed participant counts and sanitized errors.
- `TrainingClientResult`: run/round/client relation and success/failure state; avoid publishing small-group hospital metrics by default.
- `FederatedMetric`: run/round/evaluation scope, metric key/value, horizon, protocol and evaluation dataset reference; enforce permission and suppression policy for small cohorts.
- `RunDispatch` outbox or equivalent durable queue/lease fields for crash-safe worker coordination.

Do not duplicate users, hospitals, projects, datasets, audit logs, or model artifacts. Prefer opaque artifact references, not raw storage paths.

## 7. Proposed API map and implementation status

No new endpoint is implemented as part of this inspection.

| Capability / proposed route family | Status | Notes |
|---|---|---|
| Dataset metadata `/api/v1/research/datasets*` | Existing and working by code inspection; runtime not tested | Reuse as metadata only; existing tenant checks and permissions |
| Experiment draft `/api/v1/research/experiments*` | Existing and working by code inspection; runtime not tested | Draft only; no project association, client selection, orchestration, run history or live metrics |
| Federation clients `/api/v1/federation/clients*` | Missing | List/register/detail/config/status/events/participation |
| Heartbeat/status/history `/api/v1/federation/status`, `/clients/{id}/health`, `/heartbeat`, `/connectivity-history` | Missing | Must be authenticated as service identity, not human JWT; validate and rate-limit events |
| Experiment participation `/api/v1/experiments/{id}/clients*` | Missing | Requires project-level access model and ready-client eligibility |
| Training runs `/api/v1/training-runs*` | Missing | Create, queue, start, cancel, details, rounds and participants |
| Federated metrics `/api/v1/training-runs/{id}/metrics`, `/api/v1/experiments/{id}/metrics`, `/api/v1/federated-metrics` | Missing | Existing local JSON artifacts are not an API contract or a run-linked metric store |
| Federation events `/api/v1/federation/events` | Missing | Reuse immutable audit service for actor actions; operational events need dedicated records |

Suggested permission design (requires review and seed/migration plan; do not apply yet): split read/monitor/client registration/client management, experiment read/manage, training read/manage/cancel, and metrics read. Map hospital scope and project membership in backend dependencies/service layer. Do not assume the current broad `federation:manage` grant is sufficient or apply it to all new operations.

## 8. Frontend impact

The current React app has no routes or feature modules for federation, experiments, or training runs. Phase 4 would add these incrementally to the existing design system and API client, with route visibility based on verified permissions. This is presentation logic only; FastAPI must enforce every read/write and tenant/project boundary. Start with configurable polling for observed run/event changes; add push transport only if justified by deployment needs.

Proposed routes after backend contracts exist: `/federation`, `/federation/clients`, `/federation/monitoring`, `/experiments`, `/experiments/:id`, `/training-runs`, `/training-runs/:id`, and run rounds/metrics views. Do not display unsupported status cards, alerts, latency, charts, or progress.

## 9. Key risks and prerequisites

1. **Phase 3 missing:** project-level linking/access is a hard dependency in the requested Phase 4 contract.
2. **Flower migration:** legacy API usage is deprecated; conversion and version-compatible integration have not been implemented or tested.
3. **No deployment/service auth:** current sample is localhost, insecure, and has no client identity or credential lifecycle.
4. **No production orchestration:** no worker, Control API configuration, durable queue, run persistence, event bridge, or recovery behavior exists.
5. **Method mismatch:** current Flower learner is not proven equivalent to centralized research preprocessing/evaluation; 7-day target pipeline not verified.
6. **Metrics privacy:** client/sample/subgroup outputs can reveal sensitive information; retention, aggregation thresholds, and suppression must be designed before showing metrics.
7. **Environment verification:** `.venv` Python launcher is unavailable and global Python lacks Flower import; database/backend/frontend integration and automated suites were not run during this inspection.
8. **Dirty baseline:** large uncommitted Phase 1 worktree makes integration conflicts/regression more likely; Phase 4 changes should be isolated and preserve existing modifications.

## 10. Recommended staged implementation order

1. Resolve and implement Phase 3 project/member/access foundations, or explicitly approve a bounded Phase 4 scope that uses current hospital-scoped research experiments without claiming project support.
2. Restore a usable Python environment and verify existing backend/frontend tests and database migration baseline before changes.
3. Build a Flower 1.42 App/FAB spike from current FedAvg scripts; run local simulation and compare behavior while retaining old scripts.
4. Select deployment topology and threat model: SuperLink/SuperNode placement, TLS certificates, managed authentication keys, enrollment, rotation/revocation, firewall/service endpoints, Control API credentials.
5. Finalize migration/API/permission design, then implement federation client registration/event ingestion and client status lifecycle.
6. Implement experiment-client association and validation against project, dataset, horizon and client protocol.
7. Implement durable worker/outbox, Flower run submission/cancellation/status reconciliation, round/participant persistence, and failure recovery.
8. Add only metrics actually emitted by the verified Flower app/evaluation protocol, with cohort suppression and audit boundaries.
9. Add React pages after API schemas are stable; verify 401/403, tenant/project isolation, no-secret responses, and responsive UI.
10. Run full backend/frontend suites plus TLS/authenticated client integration and worker restart/recovery tests; document simulation vs real deployment clearly.

## 11. Approval boundary

This report completes the requested inspection and detailed integration design. It does not authorize implementation by itself. Before proceeding, the project owner should choose:

- Whether Phase 3 must be completed first, or Phase 4 may temporarily use existing hospital-scoped experiment drafts without project association.
- Whether to migrate the legacy Flower prototype to Flower 1.42 Flower App/SuperLink/SuperNode now, including any runtime/deployment requirements.
- Whether the first deliverable should be a local simulation-only vertical slice or production-oriented client enrollment and deployment foundation.

Until those choices are approved, no Phase 4 code, schema, migration, endpoint, or configuration should be added.
