# Harness end-to-end tests

Automated tests check deterministic contracts through real CLI, implementation and
TLC executions. The counter is a fixed fixture for these checks; no agent solves it.
Assert observable verdicts, evidence validity and replay behavior. Keep repeatable
artifacts for each run.

Evaluate skill effectiveness on realistic repository tasks with an executing agent.
Assess property selection, source/model correspondence, bug reproduction and repair
under relevant concurrency and failures. Record agent interventions and failures
alongside the resulting code and verification evidence.

Run `python3 tests/e2e.py --out <new-directory>` with TLA2TOOLS configured. The suite
runs real implementations and TLC. It keeps raw logs, source snapshots, generated
adapters, counterexamples, schedules, a packaged
verification skill, and report.json so every result is inspectable and repeatable.

The verifier can fail dangerously by accepting a trace prefix, matching only action
names while ignoring state, trusting stale traces after code changes, treating a zero
process exit as a completed proof, overlooking a disabled property, treating a tool
error as a rejected trace, accepting an undetected mutant, or weakening approved
requirements. Gates must also distinguish a real modeled bug from inaccurate modeling.

Additional failure cases: edited success flags conceal an incomplete check; missing
or duplicate results conceal coverage gaps; raw logs change after verification;
rerunning into an existing directory overwrites evidence; a failing subprocess prints
success; source changes during a running suite; or packaging accepts a repair despite
a failed integration check or unresolved discrepancy. Tests must reject each case and
verify that restoring valid evidence permits acceptance again.

The suite exercises complete/corrupt real traces and first divergence, real witness
and mutation checks, TLC-generated reproduction schedules on buggy/fixed code,
packaged reruns, stale source/configuration/provenance, changed accepted definitions
and spec.md, a classified versus unclassified baseline violation, bounded simulation,
timeouts, invalid syntax, and agent versus explicit-user approval evidence. Scope is
a serial bounded counter; concurrency/fault scheduling remains a target-specific task.

The suite invokes each dedicated script directly, exercises individual trace checks
and the generated skill's convergence command, and verifies that changes to a shared
verification helper invalidate existing evidence.

The [reservation fixture](fixtures/reservation) exercises both discovery and
diagnosis on one allocator, two cancellation contracts and a sparse incident
history. The suite compares the TLC witness to the real allocator and checks the
bounded miss, invalid targets, timeout and missing contract coverage.
It also checks that the diagnosis workflow links to seven distinct internal
skills in the prescribed order.
