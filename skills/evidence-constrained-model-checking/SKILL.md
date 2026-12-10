---
name: evidence-constrained-model-checking
description: Search a source-backed reference model for executions that match both confirmed observations and the formalized symptom.
user-invocable: false
disable-model-invocation: true
---

# Evidence-constrained model checking

Given the reference model `M`, seek a trace in `Behaviors(M)` satisfying both
the confirmed observations `E(trace)` and the failure objective `F(trace)`.
For a description-only case, `E` can be true throughout and `F` supplies the target.

Write a small case `.tla` wrapper and `.cfg` over the reference model. Map each
constraint to its evidence source. Allow ordinary unobserved steps, unrecorded
values, and either order for independent observations. Use the
[incident monitor](../../templates/IncidentSearch.tla) for partial histories.
For a temporal objective, preserve the model's justified fairness assumptions.

Enable only `NoIncidentMatch` and define it so a violation witnesses the full conjunction.
Register the check with `kind: incident`, `mode: incident` and `expect: searched`.
Use the check's `timeout` field for searches that need longer than the
15-minute TLC default. Earlier runs at similar bounds can guide that choice.
Run the [case command](../../scripts/README.md#incident-search) from the FV checkout.

```sh
scripts/check-incident.sh <manifest> <check-id> <fresh-output-directory>
```

**Handoff.** Give refinement the wrapper, config, declared bounds, assumptions
and retained results. `INCIDENT_MATCH` supplies a model witness.
`NO_MATCH_WITHIN_BOUNDS` records exhaustive search of the declared scope.
`INCOMPLETE` records an interrupted or invalid check. Incident compatibility
and independent implementation conformance have separate evidence.
