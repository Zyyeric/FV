# Verification report

Project, workflow, source commit/worktree identity, artifact snapshot and date.

## Requirements and scope

Approved spec.md version; formal properties and baseline bounds; modeled operations;
source/atomicity and caller/callee audits; explicit assumptions, exclusions and unsupported scenarios.

## Results

| Check | Configuration / command | Scope | Verdict | Evidence |
|---|---|---|---|---|

Record CONFORMANT_OBSERVED, MODEL_CALIBRATED and PROPERTY_PASS/PROPERTY_VIOLATION
separately. Include the gate output, raw logs, traces/provenance, witnesses and mutants.
Incomplete or blocked work must name the missing evidence. Never call simulation
exhaustive or observed conformance universal.

## Findings and repairs

For a diagnosis, headline the cause status and give the symptom, confirmed
observations, user-approved scope and bounds. Complete this table for each candidate.

| Question | Evidence |
| --- | --- |
| Why is this state incorrect? | Applicable contract and its authority. Last satisfying and first violating witness states, expected and actual values. For liveness, the outstanding obligation and cycle. |
| How was the breach reached? | Trigger, ordering, source operation, caller/callee guards and independent fault evidence. Identify any missing prefix or supplied bad value. |
| How did it cause the observation? | Subsequent reads or transitions, a distinguishing control, and an implementation replay from an ordinary entry point. |
| What ties it to this incident? | Incident-specific evidence, competing paths, exclusions and missing observations. |

Put the raw search verdict in Results. Use **Cause not diagnosed** when the
origin remains open, retaining any established downstream effects.

For a discovery or repair, record the property, A/B/C classification, original counterexample/model, actual source
revision, minimal scenario, CONFIRMED/REFUTED/MODEL-ONLY outcome, real consequence,
reproduction evidence, candidate model validation, patch and regression/conformance
results. Retain uncertainty and limitations. No automatic merge.

## Reuse

Generated verify-project skill location, exact fresh-run commands, prerequisites,
runtime, regression sensitivity artifact, accepted-definition changes and reasons.
List added/modified files and any remaining incomplete functionality.
