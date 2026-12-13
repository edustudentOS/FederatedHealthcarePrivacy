# Phase 5 — Model Management Inspection

**Status:** Inspection and design only. No application code, database models, migrations, dependencies, API contracts, or existing workflows were changed for Phase 5.

**Checkout:** `main` tracking `origin/main`; working tree already contains numerous uncommitted Phase 1/backend changes. See the current `git status` before editing any existing file.

## Executive summary

The repository has no model registry, model-version API, version-linked evaluation report, review queue, or approval workflow. It does have a research metadata API with dataset and experiment draft records, local model/evaluation artifacts under `results/`, a centralized readmission training/evaluation script, and a legacy Flower simulation. These are not registered, immutable, or traceably linked records.

The Phase 3 Research Workspace and Phase 4 Federated Operations described by the project plan are not implemented in the inspected checkout. Specifically, there are no research project, dataset-version, preprocessing-history, training-run, training-round, or federated-metric models/APIs. The current experiment records link to a hospital, dataset, and owner, but not to a project or training run. This blocks the requested end-to-end provenance from project through exact model version and federated run.

This report establishes that gap and recommends sequencing Phase 3 and Phase 4 before the full Phase 5 provenance workflow. A narrower model registry based on current hospital-scoped experiments could be separately scoped, but it must not claim project/run traceability or production federated provenance.

## 1. Repository and change safety

- Branch: `main`, tracking `origin/main`.
- Existing working-tree changes include modified `.gitignore`, `README.md`, backend config/database/main/model package files, `requirements.txt`, and numerous untracked backend, frontend, dashboard, migration, test, and docs files.
- No Phase 2, Phase 3, or Phase 4 implementation commit was found in the inspected history. Phase 3 and 4 inspection reports are present as documentation only.
- The attachment `ttttttttt.html` is an overview-dashboard visual reference (light content area, navy sidebar, cards and blue accents). Its illustrative dashboard values are not operational model data and were not treated as instructions or evidence of backend capability.
- This step added only this new inspection report. No code, tests, or database changes were made.

## 2. Existing reusable structures

### Backend

- FastAPI app and existing API router registration in `backend/app/main.py`.
- SQLAlchemy `Hospital`, `User`, role/permission and immutable `AuditLog` models.
- JWT and current-user/permission dependencies in `backend/app/api/deps.py`; current role permissions are resolved server-side.
- Shared append-only audit service in `backend/app/services/audit_service.py`, backed by the existing immutable audit table/trigger. Do not create a second audit log.
- `ResearchDataset` and `ResearchExperiment` in `backend/app/models/research.py`, plus their Pydantic DTOs and router in `backend/app/api/v1/research.py`.
- Alembic migration chain in `backend/migrations/versions`.

### Frontend

- Existing React + TypeScript + Vite app, router, auth/session/API client, TanStack Query usage, permission guards, shared light visual design, and reusable components.
- Existing navigation includes a Models item only if shown in the visual reference; the current `frontend/src/app/App.tsx` has no model routes or model feature page.
- No model-specific query hooks, forms, tables, review interface, or evaluation visualization exist.

### Existing research/model artifacts

- `ResearchDataset` stores hospital/owner, name/source/version, SHA-256 checksum, record and feature counts, target definition, patient grouping key, preprocessing version, access classification, a `local://` artifact reference, metadata-validation fields and creation time. It is not an immutable version entity and has no project association.
- `ResearchExperiment` stores hospital/owner/dataset IDs, name, model architecture, `7d`/`30d` horizon, evaluation protocol, JSON configuration, `DRAFT`/`CANCELLED` state, optional metrics JSON and timestamps. It does not create or identify a trained model artifact.
- `backend/readmission_model.py` has a centralized 30-day readmission modeling pipeline and evaluation outputs. Other scripts/results include grouped model summaries, baseline/readmission metrics, comparison outputs and a Random Forest `.joblib` artifact.
- `clients/federated_client.py` and `server/federated_server.py` implement a local FedAvg prototype that writes local Flower outputs such as `results/flower_global_model.npz` and `results/flower_metrics.json`.
- Local outputs do not have database registration, artifact access-control policy, stable model/version IDs, verified storage references, reproducible run IDs, reviewer history, or immutable lineage. A file’s presence does not make it an approved model or a valid evaluation report.

## 3. Existing APIs and permission behavior

There is no `/api/v1/models`, `/api/v1/model-versions`, `/api/v1/model-reviews`, or equivalent route. No API currently registers models, verifies model-artifact checksums, creates immutable versions, links reports to exact versions, or transitions review status.

Existing reusable research API contracts, all under `/api/v1`:

| Capability | Current behavior | Model-management use / gap |
|---|---|---|
| `GET /research/datasets` and `GET /research/datasets/{id}` | Lists/details with platform or hospital scope; returns metadata and local artifact reference | Candidate provenance source, but not project/version-aware and reference must remain opaque/non-sensitive |
| `POST /research/datasets` | Registers metadata only; checksum must be SHA-256-shaped; unique hospital/name/version | Can be a source record; does not verify bytes at storage location |
| `GET /research/experiments` and `GET /research/experiments/{id}` | Hospital/platform-scoped experiment metadata | Candidate source experiment; no training run/model linkage |
| `GET /research/experiments/{id}/metrics` | Existing stored metrics or an explicit no-metrics response | Not a version-bound evaluation report and may be absent |
| `GET /roles`, auth `/auth/me`, audit routes | Existing RBAC/profile/audit features | Reuse existing auth, permission checks and audit service; no model-specific grants exist |

The existing permission seed includes broad permissions such as `research:manage`, `analytics:read`, `audit:read`, `federation:manage`, and `federated_metrics:read`. It does not include model registry, version, evaluation, review, approval, or archive permissions. Broad grants must not be silently reinterpreted as model-approval authority. Backend permission mapping and project scope are prerequisites.

No existing route exposes a raw model artifact download, which should remain the case until a controlled storage/access design exists.

## 4. Existing Phase 3 and Phase 4 dependencies

### Phase 3 — Research Workspace: missing

As documented in `docs/PHASE_3_INSPECTION.md`, the checkout does not contain `ResearchProject`, project memberships/access, research assets, immutable dataset-version records, or preprocessing-history records. Dataset and experiment rows are hospital-scoped. There is no project-level authorization or project reference to persist in models.

### Phase 4 — Federated Operations: missing

As documented in `docs/PHASE_4_INSPECTION.md`, there are no persisted federation clients, training runs, rounds, client results, or federated metric records, and no orchestration integration. The legacy Flower simulation is not a persisted training-run service. Thus `source_training_run` cannot reference an existing run record today.

### Consequence

The requested provenance path — project → dataset version/preprocessing → experiment → federated run → model version → evaluation report → review decision — cannot be implemented truthfully against the current schema. Adding dangling string IDs, placeholder values, or parallel project/run registries would undermine referential integrity and duplicate the planned Phase 3/4 sources of truth.

## 5. Missing functionality and required data-model work

No Phase 5 database entities or endpoints currently exist. After Phase 3/4 dependencies are implemented, a reviewed migration may introduce entities broadly equivalent to:

1. **Model** — stable identity, project FK, name/description/type/algorithm, owner, target/horizon and lifecycle summary; avoid duplicating run/dataset ownership.
2. **ModelVersion** — immutable version label and parent model FK; exact training-run/experiment/dataset-version/preprocessing provenance FKs; parameters/feature schema references; checksum; opaque artifact reference; creator and timestamps; lifecycle status.
3. **ModelEvaluation** — exact model-version FK; evaluation dataset-version FK; protocol/split metadata; stage (`TRAIN`, `VALIDATION`, `HELD_OUT_TEST`); supported metrics and confusion matrix; counts/class distribution; threshold/confidence intervals only when actually computed; evaluator and timestamp.
4. **ModelReview** — version FK, reviewer, decision/status, mandatory rejection reason, created/updated times; append-only history or immutable decision records.
5. **ModelReviewComment / StatusHistory** — only if review history cannot be represented safely and immutably within a review event model; retain actor/timestamp and avoid mutating past decisions.
6. **ModelArtifactReference** — only if an existing controlled object-store/reference service is selected. Do not duplicate binary storage or expose absolute paths. If no storage service exists, registry can store a restricted opaque reference but must not pretend to verify artifact bytes.

Add foreign keys to canonical Phase 3/4 entities rather than copied project/dataset/run identifiers. Add unique `(model_id, version_label)` and suitable indexes/check constraints for lifecycle and target horizon. Use immutable version/evaluation/review history by application rules and, where appropriate, DB constraints/triggers. No schema choice has been implemented or approved.

## 6. Security and traceability design considerations

- Preserve JWT behavior; enforce every read/write, project scope, hospital scope, and state transition in FastAPI.
- Distinguish model metadata access from artifact retrieval. Never serialize credentials, unrestricted storage paths, raw patient rows, or internal storage secrets.
- Keep review decision as an audited, transactionally validated transition. Disallow creator approval; require a separate reviewer permission and project scope; require rejection reason; do not equate research approval with clinical/deployment authorization.
- Treat model artifacts and updates as sensitive. A checksum establishes byte identity only when computed/verified against bytes; it does not establish safety, clinical validity, or provenance on its own.
- Persist evaluation metric provenance, target horizon and stage. Do not mix 7-day with 30-day results or present training metrics as held-out performance. Suppress small-group results under a defined privacy policy.
- Reuse immutable audit logs for registration, version creation, evaluation registration, submission, assignment, review comments/decisions, deprecation, archival and denied sensitive actions where current audit semantics support them.
- Avoid unrestricted model download endpoints. Any later retrieval should use an authorization-checked, expiring reference mechanism and verify checksum at registration/retrieval as required.

## 7. API status and likely additions

All model-management endpoint families from the request are **MISSING** in the current backend. They remain proposals until naming, schema and permissions are reviewed against actual Phase 3/4 contracts.

| Area | Status | Required dependency |
|---|---|---|
| Registry CRUD/list/detail | Missing | Project model/access; metadata and artifact reference policy |
| Immutable versions | Missing | Phase 4 run, Phase 3 dataset-version/preprocessing FKs |
| Evaluation reports | Missing | Version and dataset-version linkage; verified evaluation payload schema |
| Review queue/history/decision | Missing | Model-specific permission grants and reviewer/creator conflict rule |
| Status/deprecate/archive | Missing | Explicit backend state-transition service and audit events |
| Artifact verification/retrieval | Missing | Controlled storage interface and service credentials; no verified object store identified |

Potential route families in the brief can be used only after checking style/contracts in the existing API. All list endpoints should define pagination and filters; all detail endpoints should return 404 for out-of-scope records where that matches current tenant-concealment behavior.

## 8. Frontend implementation impact

The existing shared React shell and design system are reusable, but there is no model-registry page, review queue, version view, or evaluation report component. The sidebar/reference overview HTML is a visual source only; its illustrative model values must not become dashboard data.

After backend DTOs are stable, use the existing API client and TanStack Query conventions to add registry, version history/details, evaluation, and review routes. Keep review actions permission-gated for usability while relying on FastAPI for authorization. Show traceability only for persisted, verified links. Display explicit unavailable states for data the backend does not provide.

## 9. Integration risks

1. **Missing Phase 3/4 source entities:** cannot create full provenance links without those phases.
2. **No artifact store or secure download contract:** local paths and ignored output files are not suitable central references.
3. **Evaluation integrity:** existing metrics are local or experiment JSON and are not guaranteed to be tied to exact bytes/model version/test split.
4. **Horizon support:** backend experiment schema accepts 7d/30d, but verified training pipeline/evaluation coverage for both was not established.
5. **Permission gap:** no granular model review/approval policy is seeded; existing broad permissions are insufficiently specific.
6. **Immutable history:** existing audit log is immutable, but no model-version/review lifecycle constraints exist.
7. **Pre-existing dirty tree:** edits risk colliding with earlier uncommitted phase work; preserve all pre-existing files.
8. **Runtime/test limitations:** prior inspection notes Python environment/database integration constraints. This Phase 5 inspection did not run backend/frontend tests or database migration checks.

## 10. Recommended implementation sequence

1. Complete or explicitly scope the missing Phase 3 Research Workspace (projects, membership/access, dataset versions, preprocessing metadata).
2. Complete or explicitly scope Phase 4 persisted run/round/metric and model-artifact provenance; verify Flower output protocol and artifact handling.
3. Select a controlled artifact storage/reference mechanism and define checksum verification boundary.
4. Agree on model lifecycle, immutable version/evaluation/review persistence and state-transition rules.
5. Define granular model permissions and project/hospital scope, including reviewer assignment and creator self-approval prevention.
6. Design and review migration/API DTOs against canonical Phase 3/4 entities; no duplicate registries.
7. Implement backend registry and immutable version endpoints with tests and audit events.
8. Implement evaluation reports and provenance validation.
9. Implement review/approval state machine and authorization tests.
10. Implement React registry/version/evaluation/review screens using real API data.
11. Run full backend/frontend regression, project/hospital isolation, artifact integrity, and transition tests; document unsupported clinical/deployment claims.

## Readiness recommendation

**NO-GO for full Phase 5 implementation with the repository as currently represented.** Phase 3 project and version entities, Phase 4 training runs, and a controlled artifact storage contract are hard dependencies for the required traceability. **GO for the next inspection/design step** to establish those upstream contracts or to define an explicitly limited Phase 5 scope that does not claim missing lineage.

No code has been written. Per the requested implementation discipline, stop here and obtain approval of the next major step/scope before implementation.
