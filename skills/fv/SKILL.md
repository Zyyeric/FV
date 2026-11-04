---
name: fv
description: "Formally verify a promise that real code makes, with TLA+: model it, attack the model, hunt, replay findings on the real software, and report without changing product code. Use for /fv, \"verify this protocol\", \"model-check this race\", or \"can this ever happen\" questions about concurrent or distributed code."
disable-model-invocation: true
---

# /fv

You know TLA+. This skill defines done and guards against reward hacking and local minima. Read [guards.md](guards.md) first; it overrides everything else.

Work in `~/fv-work/<target>/`. Never edit the product checkout. Run TLA+ only through `scripts/fv-tlc` (run it bare for usage).

## Stages and gates

1. **Scope.** Pin the sync commit. Write each property as a plain sentence, with its harm and where the code makes the promise. Gate: the user accepts the properties. Freeze them in `accepted/`.
2. **Spec.** Write `mapping.md`: each action → file:line, plus why it is atomic. Gate: SANY passes.
3. **Sanity.** Show that the spec can be trusted. Gate, in one round with no spec change: MC runs, no action is never-taken, every `Witness_*` is reached, every property fails on a mutation that matches a plausible code break, and every violation in `triage.md` is classed A (wrong property), B (wrong spec), or C (possible bug), with evidence.
4. **Trace (L2 only).** Run the instrumented code in a scratch worktree. Gate: every trace is accepted, a corrupted trace is rejected, and a round of 3 and 4 needs no spec change.
5. **Hunt.** Use configs with bounds above MC's for each risk, exhaustive first, then deeper simulation. Gate: every config has a verdict and a scope.
6. **Replay.** Reproduce each C finding on the real software. Gate: each finding is CONFIRMED, REFUTED (fix the spec, back to 3), or MODEL-ONLY with the blocker.
7. **Hand off.** Write `report.md` from [templates/report.md](templates/report.md). Generate `verify-<area>/SKILL.md` (properties, bounds, coverage map, sync commit, one rerun command with the expected result of each check). Run it once cold, and offer to copy it into the repo.

L1 skips stage 4. Default to L1. Use L2 when the user asks for it, or when scenarios run cheaply.
