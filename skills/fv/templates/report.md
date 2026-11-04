# Verification report: <target>

Repo <path> at <sync commit>. Level L1 (model from reading the code) or L2 (model also checked against real traces). Date <date>.

## Summary

- <n> CONFIRMED, <n> MODEL-ONLY, <n> REFUTED findings; <n> properties passed within the scope below.
- One line per finding, most harmful first: "F1 (CONFIRMED): <plain sentence of what goes wrong>."

## Findings

### F1: <short title> (CONFIRMED | MODEL-ONLY)

- **Property broken:** <plain sentence>
- **Harm:** <one sentence>
- **How it happens:**
  1. <step in the code's words> (`file:line`)
  2. ...
- **Evidence:** <repro/F1/ output, or why it is still MODEL-ONLY and what would settle it>
- **Introduced by:** <commit, if known>
- **Possible fix (suggestion only, not applied):** <one or two lines>

## Properties that passed

| Property | Config | Bounds | Mode | States / depth | Verdict |
|---|---|---|---|---|---|
| P1: <sentence> | Hunt_Crash | 3 nodes, 2 crashes | exhaustive | 1.2M / 31 | holds at these bounds |
| P2: <sentence> | Hunt_Deep | 3 nodes, 4 crashes | simulation 30m | n/a | no violation found (not exhaustive) |

## How far to trust this

- **Spec checks passed:** every action taken; witnesses reached (<list>); each property failed on its mutation (<list>); L2 only: <n> real traces accepted, corrupted traces rejected.
- **Properties rewritten (case A):** <old → new, with evidence>, or none.
- **Model–code match rests on:** reading the code (L1) | reading plus <n> trace-validated scenarios (L2).
- **Left out of the model:** <list>.
- **Assumptions:** <environment and fairness assumptions>.

## Rerun

`~/fv-work/<target>/run.sh` (about <minutes> minutes). The coverage map is in manifest.md. If those files changed after <sync commit>, review the spec before trusting a pass.

## Appendix: counterexample traces

<TLA+ traces, or paths to cex.json>
