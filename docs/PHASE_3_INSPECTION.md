# Phase 3 — Research Workspace inspection

**Inspection date:** 2026-12-02 (Asia/Kolkata)  
**Repository:** `FederatedHealthcarePrivacy`  
**Branch:** `main`

## Scope and attachment handling

The pasted Phase 3 brief is the implementation request. `ttttttttt.html` and `gggggggg.md` were inspected as prior dashboard references only; their static sample counts, sample users, and unrelated breast-cancer experiment are not platform data and are not requirements for the research workspace. The requested research target is the diabetes-specific hospital readmission task with separate `7d` and `30d` horizons.

## Repository state and preservation risks

The working tree was already dirty before this Phase 3 inspection. It contains uncommitted modifications and many untracked backend, dashboard, documentation, migration, and frontend files from prior work. No file was modified during this inspection. Implementation must preserve these changes and avoid replacing existing routes or workflows. The branch is `main`; recent history contains the original project and documentation commits, but no Phase 2 commit. The implemented prior administration scope is documented as Phase 1 in `docs/PHASE_1_IMPLEMENTATION.md`.

Relevant structure:

- `backend/app/api/v1/research.py`: current research routes.
- `backend/app/models/research.py`, `backend/app/schemas/research.py`: dataset and experiment ORM/DTO contracts.
- `backend/migrations/versions/b41f81c2d930_add_research_dataset_and_experiment_metadata.py`: research tables and constraints.
- `backend/app/api/deps.py`, `backend/seed_rbac.py`: JWT identity, server-side permission checks, seeded global roles and permissions.
- `backend/app/services/audit_service.py`, `backend/app/models/audit_log.py`, audit migrations: shared audit implementation and immutability.
- `frontend/src/app/App.tsx`, `frontend/src/features/`, `frontend/src/components/`, `frontend/src/layouts/`: Phase 1 React shell; there are no research routes or feature modules yet.
- `dashboard/app.py`, `data/`, `results/`, `clients/`, and `server/`: retained local research work and Flower simulation.

## Existing backend and frontend capability

### Research APIs that already exist

All paths below are under `/api/v1`:

| Method and path | Authorization in source | Current behavior and scope |
|---|---|---|
| `GET /research/summary` | `analytics:read` | Hospital-scoped dataset/experiment counts and status counts, plus an optional local grouped-model research artifact explicitly marked unlinked and not clinically validated. |
| `GET /research/datasets` | `analytics:read` | Returns all metadata rows to platform managers; otherwise filters to the caller's hospital. Unpaginated. |
| `POST /research/datasets` | `research:manage` | Registers metadata only. Requires a hospital, unique `(hospital_id, name, version)`, positive record/feature counts, SHA-256-shaped checksum, classification, target/grouping metadata, and `local://` reference. Cross-hospital registration is rejected without platform scope. Writes an audit event. |
| `GET /research/datasets/{dataset_id}` | `analytics:read` | Returns a dataset only within the caller's hospital unless caller has `platform:manage`; inaccessible/missing IDs return 404. |
| `POST /research/datasets/{dataset_id}/validate` | `research:manage` | Performs metadata checks only (`data_contents_inspected: false`); records `PASSED` metadata status and audit event. This is not clinical validation or inspection of dataset contents. |
| `POST /research/experiments` | `research:manage` | Creates a `DRAFT` experiment for an accessible, metadata-validated dataset. Validates `prediction_horizon` separately as `7d` or `30d`, and checks the target definition for a matching horizon. Rejects patient-like keys in nested configuration. Audits creation. It does not execute training. |
| `GET /research/experiments` | `analytics:read` | Lists all experiments for platform scope or only the caller's hospital. Unpaginated. |
| `GET /research/experiments/{experiment_id}` | `analytics:read` | Gets one experiment under hospital/platform boundary. |
| `GET /research/experiments/{experiment_id}/metrics` | `analytics:read` | Returns stored metrics when present, otherwise an explicit no-metrics note. No training runner is connected. |
| `POST /research/experiments/{experiment_id}/cancel` | `research:manage` | Cancels only a `DRAFT` record; audits the event. It does not stop a running job because no executor exists. |

There is no project API, research asset API distinct from datasets, pagination/search/filter support, project owner/member management, project-level access evaluation, version history endpoint, preprocessing record endpoint, approval workflow, or project-level activity endpoint.

### Current persisted research model

`ResearchDataset` stores `id`, `hospital_id`, optional `owner_user_id`, name/source/version, SHA-256 checksum, counts, target definition, patient-grouping key, researcher-supplied quality-check labels, preprocessing version, access classification, a local artifact reference, validation status/results, and `created_at`. It has positive-count and validation-status checks, unique hospital/name/version, foreign keys to hospital/user, and hospital/owner/created indexes. It has no project relationship, update timestamp, version parent/current marker, approval state, or preprocessing history relation.

`ResearchExperiment` stores hospital/owner/dataset IDs, name, architecture, `7d`/`30d` prediction horizon, evaluation protocol, JSON configuration, `DRAFT`/`CANCELLED` status, optional metrics, and timestamps. Its dataset foreign key is restrictive. It has no project ID, execution lifecycle, run/round records, or training result provenance.

There is no separate asset, dataset-version, preprocessing, membership, access-policy, or research-activity model in the current model package. SQLAlchemy currently expresses these research foreign keys and constraints without project/member relationships because those entities do not exist.

### Authentication, RBAC, tenant scope, and audit

- FastAPI bearer JWT authentication resolves current user and current role permissions from PostgreSQL on each protected request. Cross-hospital project/data access is not modeled yet.
- Seeded global permissions include broad `analytics:read` and `research:manage`; these do not represent per-project roles. The seed includes no `research:read`, asset/version/preprocessing, approval, or access-management permissions.
- Non-platform research data listing and access are hospital-scoped. `platform:manage` enables cross-hospital reads; project-level membership is not considered.
- Audit logs are already shared and immutable. Research dataset registration/metadata validation and experiment creation/cancel generate audit records. No project/member/access, version, or preprocessing events can exist yet. Do not create a second audit table.
- Dataset and experiment DTOs do not return passwords, JWTs, or patient rows. Dataset DTO does return record counts and the `local_artifact_reference`; Phase 3 should preserve metadata minimization and ensure the reference remains an opaque, non-sensitive identifier, never an absolute filesystem path or credential.
- No upload/download route exists in the inspected research router. Existing dataset registration is metadata-only and requires a `local://` reference.

### Existing research functionality that must remain intact

- The legacy Streamlit analysis is retained at `dashboard/app.py`; it consumes local `results/` artifacts.
- `data/` contains preparation and centralized/baseline analysis scripts and a test CSV; `results/` contains local model metrics, figures, predictions and Flower outputs. These artifacts are not equivalent to registered project assets or approved model records.
- `clients/federated_client.py` reads hospital-local CSV files and computes local updates; `server/federated_server.py` runs a simple local FedAvg simulation. This is a prototype, has no authenticated production node registry or management API, and is not a research workspace job executor.
- The Phase 1 React app has login/session handling, shared light dashboard design, and administration pages. It currently has no `/research` routes, data DTOs, or research feature components. The frontend must continue to call FastAPI only; it must not access PostgreSQL.

## Phase 3 capability classification

| Capability | Inspection status | Existing pieces / gap |
|---|---|---|
| Project listing/create/detail/edit/archive | MISSING | No project table, DTOs, endpoints, search or pagination. Experiments are not projects. |
| Project ownership/members/roles | MISSING | Dataset/experiment have optional owner IDs only. No membership model or project role authorization. |
| Research asset metadata | PARTIAL | A hospital-scoped `ResearchDataset` metadata workflow exists; generic assets, project association, editing, search and asset types do not. |
| Dataset version registration/history | PARTIAL | Dataset version string plus unique hospital/name/version prevents duplicate versions; no version object, parent/current/approval state, comparison, or immutable version history API. |
| Preprocessing history | PARTIAL | One `preprocessing_version` string and researcher-supplied quality-check labels exist on a dataset. No operation records, input/output version references, status lifecycle or traceable execution metadata. |
| Access control | PARTIAL | Global `research:manage` and `analytics:read` plus hospital isolation. No project membership or asset-level authorization. |
| Research audit/activity | PARTIAL | Existing immutable audit events cover selected dataset/experiment actions. Project/member/version/preprocessing events and project-scoped activity view are absent. |
| Research dashboard | PARTIAL | `/research/summary` and dataset/experiment APIs exist, but not project/asset/version/preprocessing aggregates or membership details. |
| Training execution and federated jobs | MISSING for production | Draft/cancel-only experiment metadata and local Flower simulation; no central job execution, rounds, or participant monitoring. Out of scope for Phase 3 metadata workspace. |

## Preliminary data-model design for review

This is a design proposal only; no models, migration, routes, permissions, or UI have been created in this inspection.

1. **`research_projects`**: UUID primary key, required `hospital_id`, unique `(hospital_id, project_code)`, name/code, description/objective, one explicit `prediction_target` and `prediction_horizon` (`7d` or `30d`), status (`DRAFT`, `ACTIVE`, `COMPLETED`, `ARCHIVED`), required `created_by`, timestamps. One project represents one stated target/horizon; the diabetes 7-day and 30-day studies remain separately labeled.
2. **`research_project_members`**: project/user foreign keys, project-scoped role (`PROJECT_OWNER`, `RESEARCHER`, `REVIEWER`, `VIEWER`), granting actor/timestamps, unique `(project_id, user_id)`. Enforce same-hospital membership in service authorization and, where viable, composite database constraints. Do not add these project roles to the platform-wide `roles` table.
3. **`research_assets`**: project foreign key, hospital/owner provenance, type, name, descriptive/source metadata, visibility inherited from project membership, timestamps. Keep storage location as opaque `local://` or approved artifact reference. Do not add upload or raw data download capability.
4. **`research_asset_versions`**: immutable version row with asset foreign key, unique `(asset_id, version_number)`, SHA-256, source/schema/change/preprocessing metadata, creator/timestamp, and separate approval state/approver metadata. Never mutate a released version to represent a new dataset state. Approval remains human/backend-controlled.
5. **`research_preprocessing_records`**: immutable metadata record linked to input and output asset-version IDs, actor, operation and transformation metadata, script/pipeline reference, software versions, execution timestamp/status, and validation summary. Registering metadata must not launch a script or hospital-data job.
6. **Activity**: reuse existing immutable `audit_logs`, extending safe events and adding a project-scoped read query that enforces project membership or an explicitly authorized audit permission. No parallel activity/audit table.

The proposed member roles need a precise action map (read, metadata edit, version register, approve, membership management) enforced in FastAPI. Global RBAC should gate entry to the research APIs; project membership should further restrict each project/resource. This avoids treating frontend visibility as authorization. Permission keys and whether roles are configurable or fixed should be decided before migration/API implementation.

## Verification and readiness

This was a source/tree inspection; no application code, schema, migrations, or dependencies changed, and no test suite was run in this step. Prior Phase 1 verification records that npm installation/build could not complete in the sandbox and backend PostgreSQL tests were blocked by local socket policy. Those constraints remain relevant to later verification.

**Implementation blockers to resolve before Step 2:**

- Agree on the proposed project/member/access model, especially whether asset access is inherited from project membership or needs explicit per-asset grants.
- Decide how broad global `research:manage`/`analytics:read` permissions interact with new project-level authorization and who can create/own a project.
- Preserve existing dataset/experiment endpoint contracts while adding project association; avoid an abrupt rename of existing `ResearchDataset` or changing its client fields.
- Identify and verify a database-backed development/test environment so migrations, tenant isolation, RBAC, and audit behavior can be exercised.

**Next step after approval:** implement the approved database model and migration design (Phase 3 Step 2). No implementation has started.
