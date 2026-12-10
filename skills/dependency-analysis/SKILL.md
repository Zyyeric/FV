---
name: dependency-analysis
description: Trace a property or symptom through caller and callee contracts and bind the relevant behavior to the primary TLA+ model.
user-invocable: false
disable-model-invocation: true
---

# Analyze caller and callee contracts

Start from the property in discovery or the observed symptom in diagnosis. Follow
callers, callees, callbacks, queues and all writers of relevant state. Look for both
ways the outcome could arise and guards or recovery paths that could prevent it.

For diagnosis, begin with the formalized failure. Work backward from the
observable state or missing progress through upstream callers, downstream
dependencies, concurrent operations, failure handlers and indirect state writers.
Then trace each plausible path forward through the guards and recovery actions.
For example, both a delayed timeout and an unexpectedly short lease could explain
an early release. Record what would distinguish the mechanisms.

For each material boundary, record what the callee requires, what the caller relies
on it to provide, and where this revision enforces or violates each obligation.
Include source paths and lines, externally visible ordering, and the corresponding
primary-model actions. Keep intended guarantees as properties. Model actual guards
and failure paths. When enforcement is uncertain, explore the alternatives and state
which conclusions depend on the assumption.

Use one maintained reference model. A coarse dependency must preserve the updates
and interleavings visible at its boundary. Expand its internals when a conclusion
depends on a detail the contract cannot account for. Derive a bounded scenario and
a control from consequential contracts. Keep scenario constraints in checking
wrappers or configs and ground each restriction in the scenario or incident evidence.

Point `manifest.audits.dependencies` at the compact
[contract audit](../../scripts/README.md#dependency-audit). Recheck it against the
current objective and revision on reuse. Register source files and exercised model
actions in the existing manifest lists. The gate checks these links. The source
review establishes whether the identified boundaries cover the question.

**Diagnosis handoff.** Give reference modeling the candidate mechanisms, initial
component scope, relevant contracts and open assumptions. For a new model, mark
proposed action names in the audit and bind them to actual actions in stage 4.
