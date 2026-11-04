# Phase 4: Trace validation (L2 only)

Phase 3 catches a spec that allows too much. This phase catches a spec that allows too little. The real code runs, records what it does, and the spec must explain every recorded step.

## 1. Instrument in a scratch worktree

```
git -C <repo> worktree add ~/fv-work/<target>/wt <sync-commit>
```

Edit only the worktree. At the point where each spec action takes effect in the code (the `mapping.md` row), emit one NDJSON line:

```json
{"event": "Ack", "node": "n2", "msg": {"from": "n1", "epoch": 3}, "state": {"role": "secondary", "epoch": 3, "acked": [1, 2]}}
```

- Set `event` to the spec action's name. Put the action's parameters in their own fields.
- Make `state` a snapshot of the spec variables the action writes, taken after the step, using the spec's abstraction of the values (map real IDs to the model values n1, n2, …).
- Emit while still holding the lock or handler that makes the step atomic, so that the order in the log is the real order.
- Write all nodes into one file, ordered by a shared monotonic clock or a sequence number. For nanosecond-scale lock-free code, logging changes timing. Say so, and log per thread instead.

Save the diff as `harness/instrumentation.patch`.

## 2. Scenarios

Write scenarios that drive the protocol through the brief's good paths and faults (crash after write, leader change, message delay), using the repo's own test framework and fault injection. Each scenario writes `traces/<scenario>.ndjson`. Put the build-and-run steps in `harness/collect.sh`, and wrap every build or test in a time limit.

## 3. Trace spec

`spec/Trace.tla` extends the base spec and steps through the log:

```tla
---- MODULE Trace ----
EXTENDS MC, Json, IOUtils, Sequences, TLC
TraceLog == ndJsonDeserialize(IOEnv.FV_TRACE)   \* fv-tlc sets FV_TRACE
VARIABLE l
Line == TraceLog[l]
TraceInit == Init /\ l = 1
TraceNext ==
  /\ l <= Len(TraceLog)
  /\ \/ Line.event = "Write" /\ Write(Line.node)
     \/ Line.event = "Ack"   /\ Ack(Line.node, Line.msg)
     \* one disjunct per action that the code logs
  /\ role'[Line.node] = Line.state.role        \* logged state must match the spec's next state
  /\ l' = l + 1
\* Expected to be VIOLATED: violation = TLC consumed the whole trace.
TraceNotFullyMatched == l <= Len(TraceLog)
====
```

Use `spec/Trace.cfg` with `INIT TraceInit`, `NEXT TraceNext`, and `INVARIANT TraceNotFullyMatched`. Some environment steps cannot be logged by the code, such as a message the network drops. For each of those, add a disjunct to `TraceNext` that takes that action with `UNCHANGED l`, so that the spec can insert it between logged lines. Use as few of these as you can, because each one lets the spec explain more traces.

## 4. Validate

Run `fv-tlc trace spec/Trace.tla spec/Trace.cfg traces/<scenario>.ndjson` for every trace.

- **Able to fail.** First corrupt one trace on purpose (change a logged epoch, or swap two lines) and confirm that it is REJECTED. Keep it as `traces/corrupted-*.ndjson`. `run.sh` expects it to stay rejected.
- **REJECTED at line k.** Decide which of these happened:
  - the spec forbids something the code does → fix the spec from the code (case B: too strict) and log it in `triage.md`;
  - the instrumentation logs at the wrong point or with the wrong abstraction → fix the patch;
  - the code does something its own design forbids → record a finding (case C) with the trace as evidence.

## Exit check

- Every scenario trace is ACCEPTED, and every corrupted trace is REJECTED.
- The scenarios together take every logged action at least once (list any that are not taken).
- If the spec changed, phase 3 has been rerun and passed. Repeat 3 → 4 until one round needs no spec change.
- Remove the worktree. The patch and the traces stay in the work directory.
