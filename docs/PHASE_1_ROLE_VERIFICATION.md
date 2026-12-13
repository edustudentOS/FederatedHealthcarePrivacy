# Phase 1 — Role verification matrix

This matrix records intended UI request behavior and verified backend scope rules. The UI has not been exercised against live role accounts in this sandbox; API enforcement must be confirmed with available seeded accounts in the project's normal environment.

| Role / permission context | Overview | Hospitals | Users | Roles | Audit Logs |
|---|---|---|---|---|---|
| `SUPER_ADMIN` / `platform:manage` | Requests platform hospital list; summary and audit only when their permissions allow | Can list/create/update/status-change through platform API | User directory requires selected hospital because API has no global list; creation uses backend-returned roles and constraints | Read-only definitions from `/roles` | Read if `audit:read`; platform hospital filter supported |
| `HOSPITAL_ADMIN` | Own hospital summary and allowed user/audit data only | Requests `/hospitals/{own hospital id}`; no write controls | Requests own-scope user summary/list; create only when backend grants `users:manage` and `roles:assign_hospital`; excludes platform role and `HOSPITAL_ADMIN` assignment | Read-only roles returned by backend for its authorization scope | Read if `audit:read`; backend applies tenant scope |
| `HOSPITAL_IT_ADMIN` | Requests only endpoints allowed by permissions in `/auth/me` | Own hospital detail if a hospital ID exists; write controls absent without `platform:manage` | Users/roles routes guarded by actual `users:manage` permission | Same | Read only when `audit:read` is returned |
| `DATA_ANALYST` | Only summary/audit sections permitted by `/auth/me`; no patient data rendered | Own organization detail only when hospital ID is present | Users/roles absent unless API explicitly returns `users:manage` | Same | Read only when `audit:read` is returned |
| `DOCTOR` | No clinical workflow; only current identity and API-authorized nonclinical sections | Own organization detail only if assigned and readable | Users/roles absent unless permissions explicitly grant access | Same | Read only when `audit:read` is returned |

The UI uses permissions supplied by `/auth/me`, rather than assigning permission sets from role names. Hospital isolation and privilege escalation prevention remain enforced by FastAPI. Direct-route and API denial tests are pending because no live role accounts could be exercised in this environment.
