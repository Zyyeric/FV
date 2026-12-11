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
candidate's governing contract and why it applies, expected and actual state
at the first breach, the enabling operation, and evidence linking that breach
to the later symptom. Cite witness states, source guards, implementation replay
and its control. For pure liveness, give the violated obligation and the
progress-preventing cycle under the stated fairness.

Use **Confirmed cause** only when incident-specific evidence establishes the
mechanism. A source-backed witness and ordinary implementation reproduction
establish a **Reproduced possible cause**. While attribution remains open,
headline **Cause not diagnosed** and give the status of each candidate. This
includes an unexplained bad initial state and consequence-only replays.
For each scoped software path, give the evidence that excludes it or identify
the open question and the next discriminating
observation. Include the revision, bounds and any unexamined paths. A bounded
miss alone cannot exclude a production path.
