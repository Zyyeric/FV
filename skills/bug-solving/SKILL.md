---
name: bug-solving
description: Validate candidate repairs in TLA+ before patching confirmed implementation defects and rechecking conformance.
user-invocable: false
disable-model-invocation: true
---

# Solve confirmed bugs using the model

Primary verification script: [check_convergence.py](../../scripts/check_convergence.py). Run the repair checks declared in the manifest and enforce their acceptance conditions.

For each confirmed defect preserve bugs/<id>/original/ containing the original model,
configuration, counterexample, source revision and real reproduction. Explain the
source root cause. In candidate/ change model transitions to represent a proposed
repair, preserving the accepted properties and baseline assumptions/bounds.

Check the candidate against the original property and all relevant safety/liveness
properties. Require the original violation to disappear. Where feasible remove the
repair and confirm it returns; otherwise record the exact limitation. These snapshots
are repair experiments, not competing maintained primary specifications.

Apply the supported fix in an isolated git worktree. Rerun the original reproduction
with assertions for the repaired observable outcome, software regression tests, fresh
trace collection/conformance, and affected TLC/mutation checks. Verify the patched
code actually supports the candidate transitions and update source references. Include
new code/helpers in the manifest source scope before collecting traces.
For a new blocking distributed operation, audit every participant's call conditions
and ordering against existing sends, receives and waits. A controlled collective
double cannot establish deadlock freedom. Revisit decomposition and property
selection when a repair adds a wait, communication round, participant or shared
resource. Extend the model with the minimum surrounding in-flight work and require
the relevant progress property, with justified fairness and terminal states.
An excluded interaction that the repair now depends on is a validation obligation,
not a limitation that permits repair acceptance. Run the same concurrent-work
control on original and candidate source, then the original failure reproduction.

Feed a failed integration experiment back into manifest.discrepancies with its raw
evidence and rerun the gate. Do not leave a candidate accepted because its earlier
bounded checks passed. Preserve the former package as historical evidence; a failed
repair returns to modeling/specification before a replacement can be accepted.

Save patch.diff and validation.json with commands, raw evidence, source/model/config
hashes and outcomes. Add a manifest repairs entry as documented in scripts/README.md;
its deterministic gate requires candidate, reproduction, regression, conformance,
mutation and reversal evidence (or explicit reversal feasibility limitation). Run the
full convergence gate after integrating the candidate as the primary model.
`reversal_check` must reference a TLC check reporting PROPERTY_VIOLATION. Keep a
real-code reversal as an additional regression check; COMMAND_PASS alone does not
satisfy the model-reversal gate.

Do not modify requirements, suppress invariants, lower bounds or invent assumptions
to make a repair pass. User-intent semantics remain protected; changes return to user
review. Never automatically merge a repair. Acceptance means a reviewable patch with
model and real-code evidence, not merely a green abstract-model run.
