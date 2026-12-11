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
For a safety candidate, declare its accepted state predicates and the requirement
each expresses in `state_contracts`. Use a TLC `ALIAS` to expose those predicates
as Boolean fields in `fvContracts` on each witness state. Keep the original state
values in the alias. TLC can then find the later symptom even if an earlier state
already violated the contract. See the [worked example](../../scripts/README.md#incident-search).
Use the check's `timeout` field for searches that need longer than the
15-minute TLC default. Earlier runs at similar bounds can guide that choice.
Run the [case command](../../scripts/README.md#incident-search) from the FV checkout.

```sh
scripts/check-incident.sh <manifest> <check-id> <fresh-output-directory>
```

**Handoff.** Give refinement the wrapper, config, declared bounds, assumptions
and retained results. On a match the case command reports `CAUSE_NOT_DIAGNOSED`
with the raw `INCIDENT_MATCH`, witness, and first divergence. Compare the two
state values with the cited requirement. A violation at initialization has an
unknown predecessor. For pure liveness, identify the outstanding obligation,
the cycle that keeps it pending and the applicable fairness assumptions.
`NO_MATCH_WITHIN_BOUNDS` records exhaustive search of the declared scope.
`INCOMPLETE` records an interrupted or invalid check. Incident compatibility
and independent implementation conformance have separate evidence.
