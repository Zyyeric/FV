---
name: diagnosis-refinement
description: Check modeled explanations against the implementation, refine spurious witnesses and search for materially different causes.
user-invocable: false
disable-model-invocation: true
---

# Iterative search and refinement

Read the last incident verdict and the competing paths from the dependency audit.
Retain the original witness, bounds and evidence as the investigation evolves.

- **Spurious witness.** Find the first step that disagrees with a source guard,
  caller/callee contract, atomicity boundary or independent implementation trace.
  Revisit causal analysis for missing dependencies or reference modeling for an
  inaccurate transition. Validate the change against the implementation and
  rerun the evidence-constrained check in a fresh output directory.
- **Feasible witness.** Attempt reproduction through ordinary implementation
  entry points on the relevant revision. Compare the observed effect with the
  formalized symptom and a control run. Record the outcome or the concrete
  limitation. Within the verification budget, search for materially different
  mechanisms that fit the same evidence and failure objective. If a control
  excludes one mechanism, label that restriction as a hypothesis.
- **Bounded miss or incomplete run.** Recheck what the evidence constrains, the
  model scope, bounds and tool verdict. Resolve a recoverable execution failure.
  Revisit collection when new evidence changes an observation and formalization
  when it changes the meaning of the symptom. Preserve the evidence for each run.

**Handoff.** When the plausible mechanisms have been examined or the budget is
spent, give root cause analysis the candidates, supporting and conflicting
evidence, reproduction results, unexplored alternatives and remaining bounds.
An unsuccessful replay or bounded miss leaves a candidate open unless specific
implementation semantics or incident observations exclude it.
