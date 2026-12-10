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

For a diagnosis, give the symptom and confirmed observations. For each explanation,
record the witness, implementation evidence, incident-specific evidence, verdict,
and the next observation that would distinguish competing causes. Include bounds
and unresolved caller or callee assumptions.

For a discovery or repair, record the property, A/B/C classification, original counterexample/model, actual source
revision, minimal scenario, CONFIRMED/REFUTED/MODEL-ONLY outcome, real consequence,
reproduction evidence, candidate model validation, patch and regression/conformance
results. Retain uncertainty and limitations. No automatic merge.

## Reuse

Generated verify-project skill location, exact fresh-run commands, prerequisites,
runtime, regression sensitivity artifact, accepted-definition changes and reasons.
List added/modified files and any remaining incomplete functionality.
