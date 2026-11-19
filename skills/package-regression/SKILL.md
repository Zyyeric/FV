---
name: package-regression
description: Package a converged FV project into a reusable verify-project skill and rerun its standalone verification commands.
user-invocable: false
disable-model-invocation: true
---

# Package reusable verification

Primary verification script: [package_regression.py](../../scripts/package_regression.py). Generate and verify the reusable project skill.

Run the complete current suite and convergence gate. Include accepted spec.md,
primary TLA+ module, checking configs, source annotations/revision and audits,
instrumentation/collector commands and trace provenance, reproduction/regression
commands, mutants, witnesses, approved property definitions, assumptions and limits.
Add all supporting scripts, patches, schedules and evidence references to manifest
inputs so they are hashed and copied. Review scope before packaging.
Include later integration evidence in this review. A known failing repair or an
unvalidated progress obligation introduced by the patch blocks repair acceptance;
do not present an older passing bounded package as validation of that repair.

Run `package_regression.py <manifest> --results <results.json> --out <repo>/.claude/skills/verify-<project>`
(or the host's equivalent project skill location). It copies standalone scripts and
artifacts, writes SKILL.md and reruns the suite/gate from the packaged copy. Existing
destinations are not overwritten; create a new version and review replacement.

Follow the generated instructions cold. In a scratch worktree make a relevant source
change that breaks a property. The old evidence must become stale; recollection and
verification must catch the behavior. Revert, recollect, and confirm the complete
suite is again as expected. Preserve the test artifact and runtime in the report.

On future revisions diff mapped code from the recorded commit, audit changed guards,
state updates and atomicity, update justified model correspondence, recollect traces,
and rerun checks before accepting new evidence. Do not update source identity alone.

Acceptance: generated commands execute successfully, packaged verification is current,
known findings remain visible, the regression sensitivity check works, and the report
states bounded/observed assurance and remaining limitations. Leave patches reviewable.
