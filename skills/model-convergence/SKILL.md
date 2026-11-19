---
name: model-convergence
description: Mechanically check real execution conformance, calibrate a TLA+ model and enforce versioned FV convergence gates.
user-invocable: false
disable-model-invocation: true
---

# Converge implementation and model

Primary verification script: [check_convergence.py](../../scripts/check_convergence.py). Run the manifest checks and convergence gate with `--out <fresh-directory>`; use `--results` to inspect existing evidence.

Iterate: source/model audit → real traces → complete conformance → reachability and
mutation calibration → baseline TLC → discrepancy classification → affected revisions
and reruns. Use [scripts/README.md](../../scripts/README.md) for commands and schema.

Instrument significant events in an isolated worktree, preferably with existing
logging/hooks. Record action, observed state, operation ID, sequence, thread/process,
parameters and outcome as NDJSON. Log within the relevant atomic boundary; never
calculate "observations" from the model. Preserve production semantics. If logging
perturbs lock-free timing, document it and use suitable per-thread instrumentation.
Use [collect_traces.py](../../scripts/collect_traces.py) to bind actual output to source commit, scoped file hashes and
worktree diff identity. Include every relevant source/instrumentation file in scope.

Use [check_traces.py](../../scripts/check_traces.py) to inspect an individual trace check.
Create mapping.json with model variables and action expressions; use event.params
for parameters. The suite generates Trace.tla/Trace.cfg against the primary model,
checks initial and post-state equality, and accepts only when TraceNotFullyMatched
is violated after every event is consumed. The default adapter has no silent steps.
Legitimate unobserved behavior must be encoded as a bounded, source-justified action
expression with constrained stuttering/abstraction and included in the atomicity
audit; if it cannot be represented safely, report the limitation. Never add arbitrary
silent reachability just to explain a trace. First-divergence event numbers apply
to this one-observation-per-transition adapter.

Require every declared scenario trace to pass and corrupted controls to be rejected.
Malformed, absent or unvalidated traces do not count. List exact exercised actions
and unsupported scenarios. Use TLC reachable behaviors/counterexamples to derive
additional executable schedules where real APIs permit it; prioritize uncovered
transitions, concurrency, timeout/crash, reuse, stale generations and historical
paths. Preserve generated schedules and outcomes; do not build a general scheduler
when the target lacks reliable control interfaces.

Calibration requires witnesses for important actions, nonzero TLC action coverage,
mutation violations for every accepted property, no unexplained unreachable actions,
and source/atomicity audits. Witness invariants are false in states that must be
reachable; run them with witness mode. Use a separate config/check for each witness:
an earlier false invariant can prevent TLC from evaluating later witnesses in the
same state. Missing witness evidence is not proof that an action is unreachable.
Mutants must preserve accepted definitions
while removing one plausible protection. Do not delete an undetected mutant. Compare
historical buggy/fixed versions when available, otherwise record the limitation.
Check liveness exhaustively under justified fairness, never infer it from simulation.

Classify every baseline counterexample before changing artifacts:
- A: unsupported requirement → revisit spec.md; user intent needs renewed approval.
- B: inaccurate model → fix it and rerun conformance and TLC.
- C: valid property, faithful reachable model behavior → preserve a potential code bug.
Search source for missing blockers (epochs, resets, leases, flags, quorums, budgets)
before classifying C. After two unsuccessful model fixes to the same discrepancy,
revisit atomicity and initial state. A real bug can coexist with model fidelity.

Run `python3 scripts/check_convergence.py <manifest> --out <fresh-directory>`. Gate acceptance requires completed positive and
negative traces, declared scenario/action coverage, witnesses, mutation sensitivity,
explicit baseline outcomes, classified C violations, resolved fidelity discrepancies,
unchanged accepted properties, and consistent source/artifact/provenance versions.
The statuses distinguish CONFORMANT_OBSERVED, MODEL_CALIBRATED, PROPERTY_PASS,
PROPERTY_VIOLATION, INCOMPLETE and BLOCKED. Changed inputs invalidate all dependent
suite results conservatively. Keep findings when advancing to bug-hunting.
Observed traces show tested conformance, not all possible implementation executions.
