# Agent-driven verification

Use this workflow for an existing implementation. Run from the target repository;
resolve framework skills and scripts relative to the installed FV checkout.

1. **spec-generation** → `.fv/<project>/spec.md` contains evidence-backed
   requirements, examples, assumptions, scope and uncertainties. Generate it
   autonomously; resolve material uncertainty from available evidence. Do not
   require a separate adversarial review or user approval stage.
2. **formal-modeling** → one source-anchored `<project>.tla`, baseline configuration,
   accepted property hashes, and successful SANY output. Model the real code,
   including suspected defects. Record the actual base commit and worktree identity.
3. **model-convergence** → collect real traces, check source correspondence,
   validate complete conformance, calibrate reachability/mutations, and run baseline
   TLC. Classify discrepancies A/B/C. Return to modeling or spec generation when
   justified, recollect traces after source changes, and rerun affected checks.
   Advance only when `check_convergence.py` returns `CONVERGED`. A classified C property
   violation can coexist with faithful modeling and must be carried forward.
4. **bug-hunting** → targeted fault/interleaving configurations and classified
   findings, with real-code reproduction or an explicit model-only limitation.
5. **bug-solving** → confirmed defects receive candidate-model checks first,
   isolated code patches second, and reproduction/regression/conformance/TLC
   checks after. Loop through convergence for every affected artifact. If no
   confirmed defect needs repair, record that outcome; do not invent a repair.
6. **package-regression** → a fresh-tested `verify-<project>` skill and evidence.

Read each named `skills/<name>/SKILL.md` when entering its stage. Save the stage,
checks, classifications, limitations and versions in `manifest.json`. On resume,
run the gate against recorded results before trusting a completed stage. The gate
conservatively invalidates the entire suite when any declared dependency changes.
Never stop at a model-only architecture proposal when implementation is authorized.
