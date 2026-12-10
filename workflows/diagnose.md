# Diagnose an observed failure

Invoke `/fv diagnose: <observed symptom>` with the relevant source. Logs, metrics,
stack traces and prior FV artifacts are optional. A description alone can start a case.

1. **Record the incident.** Capture the affected revision and configuration when
   known. In a short case note record the symptom, confirmed observations with
   provenance, inferences, and unknowns. Formalize the symptom as an observable
   state, event history or temporal property. A finite wait establishes an elapsed
   delay. A claim of indefinite waiting needs justified progress assumptions.
2. **Run [dependency-analysis](../skills/dependency-analysis/SKILL.md).** Work backward
   from the symptom to possible causes and then forward through caller/callee guards
   and recovery. Keep competing mechanisms open. Recheck the audit for this case
   even if the model and source revision already have convergence evidence.
3. **Prepare the reference model.** Follow [formal-modeling](../skills/formal-modeling/SKILL.md).
   Reuse or extend the primary model and validate it with independent implementation
   traces and [convergence](../skills/model-convergence/SKILL.md) where available.
   Use workflow `diagnose` for a new project. When reusing an approved project, keep
   its workflow, approval and baseline. Use fresh case artifacts and declare the case
   note and underlying evidence in `inputs`. Record missing fidelity evidence.
4. **Search the observed failure.** Write a TLA+ checking wrapper over the primary
   model and a case-specific TLC config. Encode only supported ordering and observed
   fields. Allow ordinary unobserved model steps. Register an incident check and run
   [check-incident.sh](../scripts/check-incident.sh) as described in the
   [case example](../scripts/README.md#incident-search). Inspect the witness and test
   other plausible mechanisms. For a bounded miss, review the observations, model
   boundary, bounds and assumptions. A timeout leaves the search incomplete.
5. **Report attribution.** For each materially different mechanism record the
   supporting and conflicting observations, model witness, implementation evidence
   and assumptions. Classify it as a confirmed incident cause, reproduced possible
   cause, feasible candidate, unresolved candidate or ruled out by specific evidence.
   Reproduction through normal code establishes feasibility. Incident attribution
   requires evidence tying that mechanism to the actual event. If several explanations
   fit, identify the next observation that would distinguish them. Close with the
   search limits. Repair is a separate user decision.
