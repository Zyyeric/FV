# Phase 3: Sanity — attack the spec before trusting it

A spec that passes may be wrong in two ways. It may allow behaviors the code cannot have, which causes false alarms. Or it may forbid behaviors the code does have, or be unable to reach the interesting states at all, which causes false passes. A false pass is worse, because it looks like a proof. This phase uses the model checker against the spec itself. Bug hunting comes later, and only on a spec that has survived this phase.

Run every check through `fv-tlc`, and log every result and every change in `triage.md`.

## 1. It runs

Run `fv-tlc check spec/MC.tla spec/MC.cfg` with the smallest constants. It must finish within the budget. If it times out at the smallest bounds, the state is too detailed. Go back to phase 2 and abstract. Do not add constraints that cut off behaviors.

## 2. Every action happens

Read the `never-taken actions` line. An action that is never taken is a spec bug until shown otherwise: a guard that is too strong, a precondition that cannot hold at these bounds, or a typo in `Next`. Fix it from the code (case B), or write down why it cannot happen at these bounds and raise the bound in a separate config that reaches it.

## 3. The interesting states are reachable (witnesses)

List the states that the code and its tests show must be reachable. Cover each property's "good path" (a write is acknowledged, a failover completes, a repair finishes) and each fault (a crash after a write and before its ack, a lost message, a restart). Write each one as an invariant that is false exactly in that state, and name it `Witness_<Name>`:

```tla
\* Reachable: some write is acknowledged to the client.
Witness_WriteAcked == \A w \in Writes : w.status # "acked"
```

Put them in `spec/W.cfg` (the same constants, with only the `Witness_*` invariants) and run `fv-tlc witness spec/MC.tla spec/W.cfg`. Every witness must be reached. A missing witness means the spec is over-constrained, or the config is too small to get there. Fix that before going on. A property that holds only because its triggering state cannot be reached is vacuous.

## 4. Every property can fail (mutations)

For each property, find the code that protects it: a guard, a check, an ordering, an fsync. Copy the spec to `spec/Mut_<Property>_<Change>.tla` and remove or reorder that one protection, as a developer plausibly could, and cite the file:line it corresponds to. Run `fv-tlc check` with a config that checks only that property. It must report a violation. If it does not, the property is too weak, or the spec does not model what the guard protects. Fix that, and never delete the mutation to make the problem go away. Keep the mutation files, because `run.sh` reruns them and expects each to fail.

## 5. Triage every violation

For each violation of a real property, read `cex.json` and walk the steps against the code, one action at a time, using `mapping.md`. Classify it:

| Case | Meaning | Action |
|---|---|---|
| **A**: the property is wrong | The code never promised this, and evidence (docs, tests, comments, or the user) shows the real promise | Rewrite the property, citing the evidence. Flag it for the report. Never use A only because the property fails. |
| **B**: the spec is wrong | Some step cannot happen in the code: a missing guard, a wrong atomicity, a wrong initial state | Fix the spec from the code, cite the file:line, and update `mapping.md` |
| **C**: possible real bug | Every step looks possible in the code | Record it as finding F<n>, status MODEL-ONLY, and save the counterexample. Do not change the spec. Move that property to its own config so the other checks can continue. |

After each A or B fix, rerun checks 1–4, since a fix can make something unreachable.

When unsure between B and C, settle it with the code. If reading the code cannot decide it, mark it C, because phase 6 will settle it with a real run.

## Exit check

The phase passes when, in one round with no spec change:

- MC.cfg finishes with no violation except recorded C findings;
- no action is never-taken without a written reason;
- all witnesses are reached;
- every property has at least one mutation that fails;
- `triage.md` lists every A, B, and C, with its evidence.

At L2, go to phase 4. If phase 4 changes the spec, come back and rerun this phase.
