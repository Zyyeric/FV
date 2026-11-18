# End-to-end failure scenarios

Run `python3 tests/e2e.py --out <new-directory>` with TLA2TOOLS configured. The suite
runs real implementations and TLC, not isolated mock-based validator tests. It keeps
raw logs, source snapshots, generated adapters, counterexamples, schedules, a packaged
verification skill, and report.json so every result is inspectable and repeatable.

The verifier can fail dangerously by accepting a trace prefix, matching only action
names while ignoring state, trusting stale traces after code changes, treating a zero
process exit as a completed proof, overlooking a disabled property, treating a tool
error as a rejected trace, accepting an undetected mutant, or weakening approved
requirements. Gates must also distinguish a real modeled bug from inaccurate modeling.

The suite exercises complete/corrupt real traces and first divergence, real witness
and mutation checks, TLC-generated reproduction schedules on buggy/fixed code,
packaged reruns, stale source/configuration/provenance, changed accepted definitions
and spec.md, a classified versus unclassified baseline violation, bounded simulation,
timeouts, invalid syntax, and agent versus explicit-user approval evidence. Scope is
a serial bounded counter; concurrency/fault scheduling remains a target-specific task.

The suite invokes each dedicated script directly, exercises individual trace checks
and the generated skill's convergence command, and verifies that changes to a shared
verification helper invalidate existing evidence.
