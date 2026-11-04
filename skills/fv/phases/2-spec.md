# Phase 2: Spec

Model the code as a TLA+ state machine that is small enough to check and true enough to trust.

## Steps

1. **State.** For each property, find the variables that decide it: roles, epochs or generations, logs, commit points, in-flight messages, durable versus volatile state. Abstract everything else. A data block becomes a value from a small set, buffers and metrics disappear, and a map becomes a function over a small domain. Keep volatile and durable copies separate wherever a crash can split them.
2. **Atomic actions.** Split the code into steps that no other thread or node can observe halfway. Draw a boundary at every lock release, `await`, network send or receive, disk write or fsync, and callback. Use one action per message handler or critical section, and give each action parameters (the node, the message). A step that is too coarse hides real interleavings. A step that is too fine blows up the state space without finding anything new.
3. **Environment.** Add fault actions from the brief: Crash, Restart, message loss, duplication, and reordering (model the network as a set or bag), disk tears, and timer firing. Give each fault a counter bounded by a constant, so that the bound appears in the config and the report.
4. **Write it.**
   - `Base.tla` holds the CONSTANTS, VARIABLES, `vars`, `Init`, the actions, `Next` as a disjunction of named actions (`Next == \E n \in Node : Write(n) \/ Ack(n) \/ ...`), the properties, and `TypeOK`.
   - Put the plain sentence from the brief in a comment above each property.
   - `MC.tla` extends Base with the model values. `MC.cfg` holds the small constants, `INVARIANT TypeOK` plus the safety properties, `PROPERTY` for liveness, and `CHECK_DEADLOCK FALSE` only when the code has legitimate end states. If it does, add a `Done` action instead where you can.
5. **Mapping.** In `mapping.md`, write a row for each action: the action name, file:line at the sync commit, what it reads and writes, why it is atomic (for example "runs under `partition_lock_`; no I/O inside"), and the abstractions applied. Write a row for each environment action giving the assumption it encodes.
6. **Parse.** Run `fv-tlc sany spec/MC.tla` and fix it until it passes.

## Output

`spec/Base.tla`, `spec/MC.tla`, `spec/MC.cfg`, `mapping.md`, and the coverage map in `manifest.md` (every file and function that the mapping cites).

## Exit check

- SANY passes.
- Every action and every environment assumption has a mapping row.
- Every property in the brief appears in the spec with its plain sentence.
