# Phase 1 — Test report

## Environment

The frontend source and test configuration were prepared. The sandbox could not resolve `registry.npmjs.org` during `npm install` (`ENOTFOUND`), so npm dependencies were not installed and no lockfile was generated.

## Results

| Check | Result | Notes |
|---|---|---|
| `npm install` | Blocked | DNS/network failure resolving `registry.npmjs.org`. |
| `npm run build` | Failed to start | `tsc` was not recognized because npm dependencies are absent. |
| `npm test` | Failed to start | `vitest` was not recognized because npm dependencies are absent. |
| Backend full suite (`python -m pytest -q`) | Failed during setup | Rerun collected 17 tests; all 17 errored while opening PostgreSQL at `127.0.0.1:5432` with `WinError 10013`. No application assertions ran. |
| Browser/API integration | Not verified | Local service/socket access was restricted; no live authenticated session or test-role accounts were available. |
| Legacy Streamlit syntax | Passed in Phase 0 | Restored `dashboard/app.py` compiled; this phase did not modify the legacy app. |

No test is reported as passing unless it actually ran. Retry installation/build/tests in the normal Windows development environment with registry access and PostgreSQL available. Test failures must be fixed or documented before treating Phase 1 as verified.
