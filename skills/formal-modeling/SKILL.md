---
name: formal-modeling
description: Build one source-anchored primary TLA+ model from spec.md and protect its accepted properties.
user-invocable: false
disable-model-invocation: true
---

# Formalize the specification

Primary verification script: [check_syntax.py](../../scripts/check_syntax.py). Check the primary formal module with SANY.

Read spec.md and current source (when present). Write one `<project>.tla` containing
variables, Init, named guarded actions, Next, a temporal specification, invariants,
applicable liveness properties, and explicit fault/environment assumptions. Every
correctness property must reference a requirement ID from spec.md. Keep top-level
non-parameterized correctness definitions flush-left so `accept_spec.py` can freeze
the complete definition body. Record transitive property helpers in the source audit
and inputs; a helper change must not silently weaken an accepted guarantee.

Agent-driven: faithfully represent relevant code, including defects. User-intent:
represent the approved behavior first, implement software next, then add source
references and establish conformance. Do not create a second competing model.

For existing code and diagnosis, use the [contract audit](../../scripts/README.md#dependency-audit)
to choose the primary model's boundary. Retain the caller and callee behavior needed
by each selected property or symptom. Reuse checked behavior across scenario wrappers.

For diagnosis, compare the existing reference model with the incident revision,
configuration and candidate paths from causal analysis. Reuse it where it fits,
adapt missing behavior, or construct a primary model when none exists. Choose
granularity per component. Preserve visible caller/callee effects, asynchronous
handoffs, failure handling and interleavings that can change the symptom. Bind
the case objective and audited contract actions to the resulting model. Use
`workflow: diagnose` for a new project. A reused user-intent project retains its
workflow, approval and baseline.

For an incident, include the writers, readers and caller/callee obligations
that can account for the first incorrect state. Model a real writer, including
its actual guards, even when it directly writes a bad value. Admit an external
fault as an incident premise only with independent evidence at that boundary.
Put hypothetical injections in labeled consequence-only controls. A corrupt
initial value or an action that assigns the symptom leaves the origin open.

Annotate significant actions, guards and updates inline, for example:
```tla
\* Source: src/ledger.py:142-161
\* Commit: <actual full base commit>
\* Worktree: <diff hash when uncommitted>
\* Operation: Ledger.timeout_release
```
Use real git identities. Audit independently observable operations and preserve
concurrency boundaries; justify every atomic grouping. Do not remove a guard or
abstract away the mechanism that might violate the property. Add fairness only
where source/environment guarantees justify progress, citing that evidence.

Create baseline MC.cfg (optionally MC.tla extending the primary module), reachability
witnesses, mutants and trace mappings. Every required invariant/temporal property
must be enabled, not just defined. Do not lower accepted baseline bounds, add
constraints, drop faults or coarsen atomicity to eliminate a counterexample.

Create manifest.json using [the CLI schema](../../scripts/README.md). Record source
and atomicity audits, assumptions and limitations. Freeze spec.md and formal
property definitions with [accept_spec.py](../../scripts/accept_spec.py). Use agent review for discovery.
For diagnosis, show the user the spec, the candidate origins and contracts,
the evidence for external faults, and any exclusions. Pause for explicit approval
before search, including on a reused model. Record the actual response with
`--by user`. If the scope excludes the suspected origin, expand it or identify
the work as a consequence-only control. User-intent projects retain explicit user approval. Record baseline bounds in
spec.md so changing them invalidates acceptance. Run `check_syntax.py` and retain its log.

Acceptance: SANY passes, source references are present wherever corresponding code
exists, properties have justified requirements and frozen definitions, and bounds
and assumptions are explicit. Report unrepresentable requirements and resolve the
discrepancy instead of claiming they were checked.

**Diagnosis handoff.** Validate the affected behavior against independent
implementation traces using the [conformance checks](../model-convergence/SKILL.md).
Investigate mismatches and rerun affected checks after adapting the model. Pass
the reference revision, contract audit, conformance evidence and coverage limits
to the search. If real traces are unavailable, label the search model-only and
record the missing fidelity evidence.
