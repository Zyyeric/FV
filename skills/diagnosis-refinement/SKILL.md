---
name: diagnosis-refinement
description: Check modeled explanations against the implementation, refine spurious witnesses and search for materially different causes.
user-invocable: false
disable-model-invocation: true
---

# Iterative search and refinement

Read the last incident verdict, the candidate mechanisms in the case report
and their contract audit. Retain the original witness, bounds and evidence.

For each match, compare the last satisfying and first violating state for the
candidate contract. Cite the expected and actual values and the source operation
that could make this transition from its predecessor. Follow that value or
effect through subsequent operations to the reported symptom. Test the link
with a control that removes the proposed mechanism while holding the evidence,
other permitted behaviors and bounds fixed. A witness can contain an earlier,
unrelated violation or recover before the symptom. Investigate those separately.

If the bad value was supplied by initialization or an injected fault, preserve
the downstream findings as conditional. Search with the injection disabled and
the candidate software paths enabled. If the prefix is missing, seek evidence
before the first bad observation or expand the model. Keep the cause open until
an implementation path or an independently observed external event explains it.

- **Spurious witness.** Find the first step that disagrees with a source guard,
  caller/callee contract, atomicity boundary or independent implementation trace.
  Revisit [causal dependency analysis](../causal-dependency-analysis/SKILL.md)
  for a missing dependency or reference modeling for an inaccurate transition.
  Validate the change against the implementation and rerun the evidence-constrained
  check in a fresh output directory.
- **Feasible witness.** Attempt reproduction through ordinary implementation
  entry points on the relevant revision. Compare the observed effect with the
  formalized symptom and a control run. Record the outcome or the concrete
  limitation. Test materially different mechanisms that fit the same evidence
  and objective. If a control disables one mechanism, record that restriction
  as a hypothesis and keep the original case available.
- **Bounded miss or incomplete run.** Scope a completed miss to the model and
  its checked bounds. If a bound excluded a candidate path, check that path
  with justified bounds. A timed-out check is `INCOMPLETE`. Inspect the TLC log.
  If exploration was progressing, retry the same model and bounds in a fresh
  output directory with a longer `timeout` when any user-set limits allow it.
  Diagnose tool or input errors before retrying.
  Revisit collection when new evidence changes an observation and formalization
  when it changes the meaning of the symptom. Preserve the evidence for each run.

**Handoff.** Continue while an available observation, source review or test
could change a candidate's assessment. Hand off once every identified mechanism
has been assessed and each open one needs evidence or capabilities currently
unavailable. Stop earlier if an explicit user limit is reached (for example,
three TLC runs). Give root cause analysis the reproduction results, evidence
for and against each candidate, search bounds, reason for stopping and any
unexamined paths. For each open candidate, name what would resolve it. An
unsuccessful replay or bounded miss leaves it open unless a specific source
guarantee or incident observation excludes it.
