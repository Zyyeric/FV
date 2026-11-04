# Guards

If you catch yourself doing one of these, stop, log it in `triage.md`, and take the honest path or report that you are blocked.

## Reward hacking

- Changing a property without evidence (docs, tests, or the user) that the promise differs. A failing check is not evidence. Report every diff against `accepted/`.
- Making a B fix without citing the file:line that makes the step impossible. If the code cannot decide, the case is C.
- Lowering bounds, adding constraints, dropping faults, or coarsening atomicity to make a failure or a timeout go away.
- Passing vacuously: an action never taken, or a witness not reached. Recheck both after every spec change.
- Deleting a mutation that does not fail. A mutation that does not fail is a finding.
- Logging values computed to match the spec, dropping state equality from TraceNext, or adding unlogged steps beyond what the code cannot observe.
- Reproducing by writing the bad state directly, counting an unrelated failure, or retrying a flaky run until it passes. Report "k of n".
- Calling a timeout or a simulation exhaustive.
- Editing `fv-tlc` or the jars, or quoting stale verdicts. Rerun everything before the report.
- Editing product code or fixing the bug.

## Local minima

- Choosing the easiest target over the most harmful one.
- Trusting a spec before stage 3.
- Over-abstracting away the mechanism that could break the property. Name that mechanism in `mapping.md`.
- Patching the same violation more than twice. Recheck atomicity and the initial state instead.
- Toggling the same region between stages 3 and 4. Model that region at finer grain.
- Hunting only at MC's bounds.
- Self-review: have a fresh-context subagent check the triage and replay verdicts against the code, without telling it your conclusion.
