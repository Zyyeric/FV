# User-intent-driven development

Use this workflow when desired behavior is the source of truth. Resolve skills and
scripts relative to the installed FV checkout; artifacts live in the target repo.

1. **[spec-elicitation](../skills/spec-elicitation/SKILL.md)** → `.fv/<project>/spec.md` captures behavior, guarantees,
   legal/illegal examples, preconditions, failure semantics and open questions.
2. **[spec-review-user](../skills/spec-review-user/SKILL.md)** → present consequential choices, incorporate feedback,
   and repeat until the user explicitly approves this exact specification version.
   Record approval evidence. No agent may approve intent on the user's behalf.
3. **[formal-modeling](../skills/formal-modeling/SKILL.md)** → create the one primary `<project>.tla` for the approved
   behavior. Record the approved `spec.md` hash and accepted formal definitions;
   run SANY. Identify caller and callee obligations in the approved design.
4. **Implement software with the host coding agent.** Implement the approved
   behavior and executable scenarios. Add source annotations to the primary model
   using real revisions, then audit correspondence and atomicity. Resolve code/model
   discrepancies: fix incorrect code, make a semantics-preserving model adjustment,
   or return to user review for any change in intended guarantees. Run
   [dependency-analysis](../skills/dependency-analysis/SKILL.md) on the implementation
   and refresh it before each hunt or reuse of the model.
5. **[model-convergence](../skills/model-convergence/SKILL.md)** → use the same instrumentation, trace conformance,
   calibration, baseline TLC and deterministic gate as agent-driven verification.
   Iterate until fidelity converges; preserve valid requirements even when the code
   violates them. Never waive conformance because the model preceded the code.
6. **[bug-hunting](../skills/bug-hunting/SKILL.md)** → use targeted configurations and real-code reproduction.
7. **[bug-solving](../skills/bug-solving/SKILL.md)** → validate model repairs against the approved properties, patch
   isolated code, and rerun reproduction, software regression and convergence.
8. **[package-regression](../skills/package-regression/SKILL.md)** → package and freshly rerun `verify-<project>`.

Read each linked skill at entry. Record stage and artifacts in
`manifest.json` after each accepted stage. Resume only after validating recorded
hashes. Requirement semantics changed at any later stage → return to step 2;
missing evidence or incomplete tools → report `INCOMPLETE` or `BLOCKED`, not success.
