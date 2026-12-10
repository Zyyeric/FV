# Agent-driven verification

Use this workflow for an existing implementation. Run from the target repository;
resolve framework skills and scripts relative to the installed FV checkout.

1. **[spec-generation](../skills/spec-generation/SKILL.md)** → `.fv/<project>/spec.md` contains evidence-backed
   requirements, examples, assumptions, scope and uncertainties. Generate it
   autonomously; resolve material uncertainty from available evidence. Do not
   require a separate adversarial review or user approval stage.
2. **[dependency-analysis](../skills/dependency-analysis/SKILL.md)** → follow each selected property across callers, callees and shared state. Refresh the contract audit even when reusing the reference model.
3. **[formal-modeling](../skills/formal-modeling/SKILL.md)** → one source-anchored `<project>.tla`, baseline configuration,
   accepted property hashes, and successful SANY output. Model the real code,
   including suspected defects. Record the actual base commit and worktree identity.
4. **[model-convergence](../skills/model-convergence/SKILL.md)** → collect real traces, check source correspondence,
   validate complete conformance, calibrate reachability/mutations, and run baseline
   TLC. Classify discrepancies A/B/C. Return to modeling or spec generation when
   justified, recollect traces after source changes, and rerun affected checks.
   Advance only when `check_convergence.py` returns `CONVERGED`. A classified C property
   violation can coexist with faithful modeling and must be carried forward.
5. **[bug-hunting](../skills/bug-hunting/SKILL.md)** → targeted fault/interleaving configurations and classified
   findings, with real-code reproduction or an explicit model-only limitation.
6. **[bug-solving](../skills/bug-solving/SKILL.md)** → confirmed defects receive candidate-model checks first,
   isolated code patches second, and reproduction/regression/conformance/TLC
   checks after. Loop through convergence for every affected artifact. If no
   confirmed defect needs repair, record that outcome; do not invent a repair.
7. **[package-regression](../skills/package-regression/SKILL.md)** → a fresh-tested `verify-<project>` skill and evidence.

Read each linked skill when entering its stage. Save the stage,
checks, classifications, limitations and versions in `manifest.json`. On resume,
run the gate against recorded results before trusting a completed stage. The gate
conservatively invalidates the entire suite when any declared dependency changes.
Never stop at a model-only architecture proposal when implementation is authorized.
