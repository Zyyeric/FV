---
name: root-cause-analysis
description: Classify candidate mechanisms by implementation feasibility and evidence linking them to the observed incident.
user-invocable: false
disable-model-invocation: true
---

# Root cause analysis

Use the case evidence and refinement results to classify each materially
different explanation. Cite what the model showed, what the implementation
did, and which observations link the mechanism to this incident.

| Classification | Evidence required |
| --- | --- |
| Confirmed cause | Incident-specific evidence establishes that this mechanism produced the observed failure. |
| Reproduced possible cause | The implementation produced the symptom through this mechanism. Its role in this incident remains open. |
| Feasible candidate | Source analysis supports a reachable mechanism. Implementation reproduction remains pending. |
| Unresolved candidate | Available evidence leaves implementation feasibility undetermined. |
| Ruled out | A specific implementation guarantee or confirmed incident observation excludes the mechanism for this case. |

For example, reproducing an old timer releasing a reused slot establishes a
possible cause. An incident record identifying that timer as the operation that
cleared the new reservation can establish attribution.

**Completion.** In the [case report](../../templates/report.md), give each
classification and its evidence, the search scope and limits, and the missing
observation that would distinguish surviving explanations. If the search found
no matching trace, report the checked revision, bounds, assumptions and any
unfinished work. An unresolved incident is a valid outcome.
