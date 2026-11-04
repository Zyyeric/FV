---
name: fv-trace
description: "Trace validation for /fv at level L2: instrument the real code in a scratch worktree, record runs as NDJSON, and require the TLA+ spec to explain every recorded step. Load this from stage 5 of the fv skill, or when asked to check a TLA+ spec against real executions."
---

# fv-trace

Stage 4 of `fv` catches a spec that allows too much. This skill catches a spec that allows too little: the real code runs, logs what it does, and the spec must explain every logged step. It uses the same files and rules as `fv`. It adds these files to the generated skill folder `<repo>/.claude/skills/verify-<area>/`, and builds, runs, and injects faults only with the commands in `tooling.md`:

| File | What it is |
|---|---|
| `harness/instrumentation.patch` | The logging added to the code, saved from the scratch worktree |
| `harness/collect.sh` | One command that applies the patch, builds, runs the scenarios, and collects the traces, each with a time limit |
| `traces/<scenario>.ndjson` | One real run: one JSON object per line, for each spec action the code took |
| `traces/corrupted-<scenario>.ndjson` | A copy with one deliberate error, such as a changed epoch or two swapped lines. It must be rejected. |
| `spec/Trace.tla`, `spec/Trace.cfg` | The trace spec. It extends `MC`, reads the log through `ndJsonDeserialize(IOEnv.FV_TRACE)`, keeps a line counter `l`, has one disjunct in `TraceNext` for each logged action (the action must be enabled, and its next state must equal the logged state), and defines `TraceNotFullyMatched == l <= Len(TraceLog)`. `Trace.cfg` uses `INIT TraceInit`, `NEXT TraceNext`, and `INVARIANT TraceNotFullyMatched`. |

## Steps

1. Create a scratch worktree at the sync commit (`git -C <repo> worktree add ~/fv-work/<target>/wt <sync-commit>`, outside the repo). At the code point of each `mapping.md` row, log the action name, its parameters, and the spec variables it writes, using the spec's abstraction of the values. Log while still holding the lock or handler that makes the step atomic, so that the order in the log is the real order.
2. Write scenarios that cover the brief's good paths and faults, using the repo's own tests and the fault injection in `tooling.md`.
3. Validate each trace with `fv_start(mode="trace", spec=".../Trace.tla", config=".../Trace.cfg", trace=...)`. ACCEPTED means the spec explains every line. REJECTED names the first line that no spec step explains. That line means one of three things: the spec is too strict (class B: fix it, citing the code), the instrumentation is wrong (fix the patch), or the code breaks its own design (class C).

**Gate:** every scenario trace is ACCEPTED, every corrupted trace is REJECTED, every logged action appears in some trace (list any that do not), and the worktree is removed. If the spec changed, go back to `fv` stage 4. Add each trace to `checks.json` (expect `accepted`, and `rejected` for corrupted ones), and record `harness/collect.sh` in the project skill so that traces can be regenerated.

## Rules

- Log the code's real state, never values computed to match the spec. Keep the state-equality check in `TraceNext`.
- Add an unlogged step only for something the code truly cannot observe, such as a message the network drops. Give it a tight precondition (otherwise TLC branches without end), and list each one.
- Logging can change the timing of nanosecond-scale lock-free code. If it might, say so, and log per thread instead of through a shared lock.
- If the same spec region changes back and forth between this skill and `fv` stage 4, the abstraction there is wrong. Model that region at finer grain.
