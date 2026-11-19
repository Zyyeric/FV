---
name: spec-elicitation
description: Develop spec.md from user intent using observable examples, failure semantics and explicit unresolved choices.
user-invocable: false
disable-model-invocation: true
---

# Elicit the intended behavior

Develop `.fv/<project>/spec.md` from the user's request. Give requirements stable
IDs. Capture observable behavior, safety and applicable liveness guarantees,
preconditions, constraints, environment/fault assumptions, failure semantics and
legal/illegal examples. Distinguish requirements from implementation preferences.

Identify material ambiguities with concrete scenarios: two concurrent requests,
a retry after an unknown outcome, timeout versus cancellation, or restart after a
partial write. Ask focused questions and incorporate answers; proceed independently
on settled requirements. Record unresolved questions rather than inventing approval.

Acceptance: spec.md is specific enough to model and implement, important consequences
and uncertainties are visible, and each guarantee has a meaningful violating example.
Pass it to spec-review-user. Use this same artifact for every iteration; do not add
an intent.md or requirements.md containing duplicate requirements.
