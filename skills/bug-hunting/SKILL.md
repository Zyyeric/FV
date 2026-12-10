---
name: bug-hunting
description: Explore converged TLA+ models with targeted TLC configurations and confirm candidate defects through real code.
user-invocable: false
disable-model-invocation: true
---

# Hunt and reproduce

Primary verification script: [run_tlc.py](../../scripts/run_tlc.py). Execute targeted exhaustive or simulation configurations and retain their verdicts.

Start from converged evidence and preserve C findings discovered during convergence.
Check the [dependency audit](../dependency-analysis/SKILL.md) for this hunt. Exercise
contract interactions and the protections known to exclude them at the source revision.
For each important risk in spec.md, create MC_hunt_<risk>.cfg with explicit fault
budgets, bounds and environment assumptions. Run bounded exhaustive check mode;
use finite simulation for deeper exploration when useful. A timeout is incomplete;
a completed simulation is sampled evidence, never an exhaustive pass.

Use the same run_tlc.py and suite verdicts, enabled-property checks and raw logs. For
each violation record under bugs/<id>: requirement and formal property, config and
assumptions, original counterexample/model, source locations and exact revision,
minimal triggering scenario, and A/B/C analysis. Explain whether the scenario is
reachable in actual code and what observable consequence follows.

Reproduce C findings through real code paths in a disposable worktree with bounded
commands and controlled schedules. Translate counterexamples into existing test
interfaces where reliable; never directly assign the bad state. Compare the forced
schedule with a normal run. Record flaky outcomes as k/n, not retry-until-success.
Mark each finding CONFIRMED, REFUTED (return to modeling), or MODEL-ONLY with exact
missing capability or uncertainty. A TLC counterexample alone is not reproduction.

Acceptance: every declared hunt has a verdict and stated exploration scope, every
violation is classified, and every potential bug has reproduction evidence or a
specific limitation. Retain all original logs; pass confirmed defects to bug-solving.
