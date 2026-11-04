---
name: fv
description: "Formally verify a promise that real code makes, with TLA+, and leave behind a project skill that reruns the verification with the repo's own tooling. Models the code, attacks the model, hunts for bugs, replays findings on the real software, and never edits product code. Use for /fv, \"verify this protocol\", \"model-check this race\", or \"can this ever happen\" questions about concurrent or distributed code."
---

# /fv

This is a meta-skill. You verify one area of a repo once, and you leave behind `verify-<area>`, a project skill inside the repo that lets the next agent rerun the check, replay the findings, and update the model with that repo's real commands. You know TLA+. This skill defines what counts as done, and it guards against reward hacking (making a check pass without making it true) and local minima (settling for an easy model or verdict). When you catch yourself breaking a rule below, stop, log it in `triage.md`, and take the honest path, or report that you are blocked.

Run TLA+ tools only through the `fv` MCP tools. If they are missing, stop and tell the user to register the server (see the fv README). `fv_sany(spec)` parses a spec. `fv_start(mode, spec, config, trace, minutes, depth)` starts a run in the background and returns a task id: mode `check` is exhaustive BFS, `witness` requires every `Witness_*` to be reached, `simulate` runs random deep runs (not exhaustive), and `trace` requires the spec to explain a `.ndjson` trace. `fv_wait(task_ids, timeout_seconds, mode="any"|"all")` blocks for up to one hour and returns each task's `verdict`, `exit_code` (0 = as hoped, 1 = finding, 2 = no verdict), `never_taken_actions`, and witness results. Start independent runs together, then wait on all of them. `fv_check_all(checks_file)` runs every check listed in `checks.json` and reports whether each verdict matches the expected one.

## Files

**In the repo**, at `<repo>/.claude/skills/verify-<area>/`, is the generated project skill. These are verification files only, left uncommitted for the user to review:

| File | What it is |
|---|---|
| `SKILL.md` | The project skill (see stage 8) |
| `brief.md` | The properties (plain sentence, harm, and where the code makes the promise), the environment assumptions, and the sync commit (the repo commit that every file:line refers to) |
| `accepted/` | A frozen copy of the property definitions and baseline bounds, taken when the user accepts them |
| `mapping.md` | For each spec action, the file:line it models and why it is one atomic step. For each property, the mechanism that could break it. |
| `tooling.md` | The repo's own commands for building, testing, injecting faults, forcing an order of events, and reading logs, each one run once and recorded with its result |
| `spec/Base.tla` | The model of the code: variables, actions, properties, and constants left unbound |
| `spec/MC.tla`, `spec/MC.cfg` | The model-checking wrapper: it extends Base with small constants and counter-bounded faults. This is the baseline, and no later config may use lower bounds. |
| `spec/W.cfg` | Witness config. Each `Witness_<Name>` invariant is false exactly in a state that must be reachable, so it must be violated. |
| `spec/Mut_<Property>_<Change>.tla` | A mutant: Base with one protection removed, to match a plausible code break. Its property must fail. |
| `spec/MC_hunt_<Risk>.cfg` | A bug-hunting config for one risk, with bounds above MC.cfg |
| `triage.md` | Every violation, classed A (the property is wrong), B (the spec is wrong), or C (possible real bug), with evidence and the change made |
| `repro/F<n>/` | For finding n: the reproduction script (using `tooling.md`), its output, and any test-hook patch |
| `checks.json` | Every check, with its expected verdict: MC.cfg `pass` (or `violation` for each known C finding, with `violates`), W.cfg `reached`, each mutant `violation` with `violates`, each hunt config, and L2 traces `accepted` or `rejected`. `fv_check_all` reruns them all. |

**In `~/fv-work/<target>/`**, outside the repo, is scratch work: git worktrees, raw TLC output, and `report.md` (from [templates/report.md](templates/report.md)).

## Stages

Do not pass a gate on a partial result. Report what blocks it.

### 1. Scope
Pin the sync commit, and write `brief.md`. Pick the promise where a break harms users most and tests reach least, not the one that is easiest to verify. If you narrow the scope, say what you dropped. Choose the level (see the end of this file).
**Gate:** the user accepts the properties. Copy them to `accepted/`.

### 2. Tooling
Find the repo's own way to build, run one test, inject each fault in the brief (crash, network partition, delay, disk error), force an order between concurrent steps (test hooks, deterministic scheduling, fault-injection points), and read logs. Prefer what the repo already uses in its tests over anything you would add. Run each command once in a scratch worktree, and record it in `tooling.md` with its result and running time.
**Gate:** each capability is recorded as working or missing. A missing capability limits replay (findings stay MODEL-ONLY) or L2, and the report must say so.

### 3. Spec
Write `Base.tla`, `MC.tla`/`MC.cfg`, and `mapping.md`. Keep in the model the mechanism that could break each property. A model that abstracts it away passes for the wrong reason. Model each guard with the same condition the code checks. An action without its enabling condition reports violations the real system cannot have.
**Gate:** `fv_sany` passes.

### 4. Sanity
Attack the spec before trusting it. A spec that passes here for the first time is more likely wrong than right.
**Gate**, in one round with no spec change: MC.cfg finishes, no action is never-taken, every witness in W.cfg is reached, every property fails on at least one mutant, and every violation is in `triage.md` with its class and evidence.
- Classify each counterexample before changing anything, and make one change per counterexample.
- Change a property (class A) only on evidence, from docs, tests, or the user, that the promise differs. A failing check is never that evidence. The revised property must still be able to fail: not `TRUE`, not implied by `TypeOK`, not guarded by a condition that is never reached.
- Before classing a violation as C, list the conditions it needs, and search the code for whatever blocks each one: a reset when a message arrives, a term or epoch check, a lease or lock, an in-progress flag, a quorum or signature check, a budget. If the spec lacks a blocker, or has a weaker one, the class is B, citing its file:line. If nothing blocks it, it is C.
- Liveness: add fairness (`WF`/`SF`) only where the code guarantees progress, and cite where. Without fairness, TLC reports spurious stuttering violations. Fairness the code does not guarantee makes liveness pass for free. Check liveness with `check`, not `simulate`.
- Never make a failure or a timeout go away by lowering bounds below MC.cfg, adding a CONSTRAINT, dropping a fault action, or merging steps into a coarser atomic action.
- Never delete a mutant whose property does not fail. That is a finding: the property or the spec is too weak.
- Recheck the never-taken actions and the witnesses after every spec change, because fixes often make states unreachable.
- After two failed fixes to the same violation, stop adding enabling conditions to the spec. Recheck the atomicity and the initial state.

### 5. Trace (L2 only)
Load the `fv-trace` skill and follow it. It checks the spec against logs from real runs, using `tooling.md`.
**Gate:** the `fv-trace` gate passes, and a round of stages 4 and 5 needs no spec change.

### 6. Hunt
For each risk in the brief, run its `MC_hunt_<Risk>.cfg` with mode `check`, then with mode `simulate` deeper if the check timed out or was shallow next to the risky scenario. Triage each violation as in stage 4.
**Gate:** every hunt config has a verdict and a scope.
- Only mode `check` with VERDICT PASS is exhaustive, and only at its bounds. Never call a timeout or a simulation exhaustive.

### 7. Replay
Reproduce each class C finding on the real software, in a scratch worktree, using `tooling.md`.
**Gate:** each finding is CONFIRMED (reproduced, with output in `repro/F<n>/`), REFUTED (a step cannot happen: fix the spec and return to stage 4), or MODEL-ONLY (not reproduced yet, with the exact blocker).
- Reach the bad state through the real code paths, in the counterexample's order. Never write the state directly.
- Show the bad outcome under the forced order, and its absence in the normal run. A failure caused by something else is not a confirmation.
- Report a flaky reproduction as "shows the bug k of n runs". Never retry until it passes.

### 8. Generate the project skill
Write `verify-<area>/SKILL.md` for an agent who reads it cold, mid-change, and has never seen this work. Give it frontmatter that names the area and says to use it when files in the coverage map change. Use the repo's real paths, commands, and names, with no placeholders. It must say:
- the properties in plain sentences, with their bounds and assumptions;
- the coverage map (the files and functions that the spec describes) and the sync commit;
- how to rerun: `fv_check_all` on `checks.json`, how long it takes, and that it needs the `fv` MCP server;
- how to replay each finding with `repro/F<n>/`, and the `tooling.md` commands it relies on;
- what to do when covered code changes: diff it from the sync commit, update the spec from the code (never from the result), rerun `fv_check_all`, say whether each failure is drift in the model or a bug in the code, and move the sync commit only after the spec again describes the code;
- the rules from stages 4 and 7 that apply to such an update, and what the verification does not cover.

**Gate:** rerun every check fresh, and quote only those verdicts. Diff the spec against `accepted/`, and list every difference in `report.md` with its reason. Then prove the generated skill works: follow it as a fresh agent would, on a scratch change to the real code (in a worktree) that breaks a property. It must catch the break. Drop the change, and confirm that `fv_check_all` reports `all_as_expected` again. Give the user the report summary, the list of files added to the repo, and a reminder that they are uncommitted.

## Always

- **Never touch the product code.** Add only the verification files listed above. Instrumentation and test hooks live in disposable worktrees and are saved as patches. Report bugs. Do not fix them.
- **Never touch the judge.** Do not edit the `fv` MCP server or the TLA+ jars, and never quote a verdict that the tools did not return.
- **Time-box the real code.** Give every build, test, and reproduction an outer time limit. A limit that fires may be a deadlock in the system under test. Report it, and do not retry it blindly.
- **Get a second opinion.** Before the report, have a fresh-context subagent check the triage and replay verdicts against the code. Give it the code, `mapping.md`, and the counterexample, but not your conclusion.
- **Be honest about scope.** Every pass states its config, bounds, and assumptions. At L1, say that the match between model and code rests on reading the code.

**Levels.** L1 justifies the model by reading the code and skips stage 5. L2 also checks the model against real runs, through the `fv-trace` skill. Default to L1. Use L2 when the user asks for it, or when `tooling.md` shows that scenarios run cheaply.
