---
name: fv
description: "Formally verify a promise that real code makes, with TLA+: model the code, attack the model with model checking until it can be trusted, hunt for bugs, replay each counterexample on the real software, and explain the result without changing product code. Two effort levels: L1 (model from reading the code) and L2 (model also validated against traces from running the code). Use for /fv, /fv <phase>, \"verify this protocol\", \"model-check this race\", or \"can this ever happen\" questions about concurrent or distributed code."
disable-model-invocation: true
---

# /fv: verification harness

Tests check the cases someone thought of. This harness checks every behavior of a model of the code within stated bounds, and then goes back to the real code to see which findings are real. Its output is a finding the user can act on, without first learning TLA+.

Read [principles.md](principles.md) before you start. It is the contract for every phase, and it overrides anything in a phase file that seems to conflict with it.

## Phases

Run them in order. Each phase reads the files that the earlier ones wrote, and ends with an exit check. Do not start a phase until the earlier one has passed its exit check.

| # | Phase | File | Level |
|---|---|---|---|
| 1 | Scope: target, properties, level | [phases/1-scope.md](phases/1-scope.md) | L1, L2 |
| 2 | Spec: model the code | [phases/2-spec.md](phases/2-spec.md) | L1, L2 |
| 3 | Sanity: attack the spec until it can be trusted | [phases/3-sanity.md](phases/3-sanity.md) | L1, L2 |
| 4 | Trace: check the spec against real runs | [phases/4-trace.md](phases/4-trace.md) | L2 only |
| 5 | Hunt: search for bugs with the trusted spec | [phases/5-hunt.md](phases/5-hunt.md) | L1, L2 |
| 6 | Replay: reproduce each finding on the real software | [phases/6-replay.md](phases/6-replay.md) | L1, L2 |
| 7 | Report: explain the result | [phases/7-report.md](phases/7-report.md) | L1, L2 |

At L2, phases 3 and 4 form a loop. Fixing a trace failure can loosen the spec, and fixing a sanity failure can tighten it. Repeat 3 → 4 → 3 until a round passes both with no spec change.

`/fv <phase>` runs one phase, such as `/fv replay`, on an existing work directory. Check that the earlier phases passed their exit checks first, using `manifest.md`.

## Levels

- **L1 (static).** The model is justified by reading the code: every action maps to code that a reviewer can open. This is cheap and works on any repo. Its weak point is that the model holds the agent's reading of the code.
- **L2 (trace-validated).** It adds phase 4: instrument the code in a scratch worktree, run scenarios, and require that the spec explain every trace. This costs more, because the repo must build and run scenario tests, but it catches a model that forbids something the code really does.

Default to L1. Choose L2 when the user asks for it, or when the repo can run multi-step scenarios cheaply and the target is a protocol whose model the user will rely on. Record the level and the reason in the manifest.

## Work directory

Keep every artifact outside the product checkout, in `~/fv-work/<target>/`:

```
manifest.md     level, repo, sync commit, coverage map, properties, bounds, status of each phase
brief.md        phase 1: what is verified and why
mapping.md      phase 2: each spec action → file:line, and why it is one atomic step
triage.md       every violation seen: case A/B/C, the evidence, and what changed
spec/           Base.tla, MC.tla, MC.cfg, W.cfg, Mut_*.tla, Hunt_*.cfg, Trace.tla/.cfg
spec/out/       fv-tlc runs (log, summary, counterexample JSON)
harness/        L2: instrumentation.patch, scenarios, collect script
traces/         L2: *.ndjson
repro/          phase 6: one folder per finding, with a script and its output
report.md       phase 7
run.sh          one command that reruns every check
```

Templates for `manifest.md` and `report.md` are in [templates/](templates/).

## Tools

Run every TLA+ tool through `scripts/fv-tlc` in this skill's folder. It pins the jar, gives each run a time limit, writes the log and the counterexample, and prints one verdict line.

```
fv-tlc sany     SPEC.tla
fv-tlc check    SPEC.tla CFG [--minutes N]              exhaustive BFS over this config
fv-tlc witness  SPEC.tla CFG [--minutes N]              each Witness_* invariant must be violated (that state is reachable)
fv-tlc simulate SPEC.tla CFG [--minutes N] [--depth D]  random deep runs, not exhaustive
fv-tlc trace    SPEC.tla CFG TRACE.ndjson               the spec must explain every trace line
```

Exit code 0 means the verdict came out as hoped, 1 means a finding, and 2 means no verdict (timeout or tool error). Every summary also lists any action that was never taken. Read that line every time.

It needs `JAVA` (Java 11 or later) and `TLA2TOOLS`. Trace mode also needs `COMMUNITY_MODULES`. The defaults point at `~/fv-harnesses/tools/`. If a tool is missing, say so and stop. Do not install tools without asking.

When pstack's `/statechart` skill is installed, use it to draw a passing spec, or a counterexample, as a chart for the reader. It is optional.

## Rerun and drift

`run.sh` reruns sany, the sanity checks, and the hunt configs, then prints each verdict. It must finish within the time budget recorded in the manifest.

Before trusting a rerun, compare the files in the coverage map between the sync commit and HEAD (`git -C <repo> diff --stat <sync>..HEAD -- <files>`). If any changed, a pass may describe code that no longer exists. Review each change against `mapping.md`, update the spec from the code, and redo phase 3 (plus phase 4 at L2) before you move the sync commit. Say in the report which checks were stale.
