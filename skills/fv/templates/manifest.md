# Manifest: <target>

- Repo: <path>
- Sync commit: <sha> (the commit at which the spec was last confirmed to describe the code)
- Level: L1 | L2. Reason: <one line>
- Time budget for run.sh: <minutes>
- Tools: TLC <version from fv-tlc summary>, Java <version>
- Updated: <date>

## Properties

| ID | Plain sentence | Kind | Status |
|---|---|---|---|
| P1 | ... | safety / liveness | passes at bounds / finding F1 / not checked |

## Bounds and assumptions

- Constants: ...
- Faults: ... (each bounded by ...)
- Environment assumptions: ...
- Fairness (liveness only): ...

## Coverage map

Files and functions that the spec describes (from mapping.md). When any of these change after the sync commit, the verification may be stale.

| File | Functions / regions | Spec actions |
|---|---|---|

## Phase status

| Phase | Status | Date | Notes |
|---|---|---|---|
| 1 Scope | | | |
| 2 Spec | | | |
| 3 Sanity | | | |
| 4 Trace (L2) | | | |
| 5 Hunt | | | |
| 6 Replay | | | |
| 7 Report | | | |
