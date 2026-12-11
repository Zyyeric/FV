---
name: failure-formalization
description: Translate a reported symptom into an observable state, history or temporal objective independent of its suspected cause.
user-invocable: false
disable-model-invocation: true
---

# Failure formalization

Read the evidence note and express the symptom as a predicate on executions,
`F(trace)`. Define the observed entities, the contract that gives the observation
its meaning, and the state, ordering or progress needed for a match. Give a
matching example and a legal example. Leave the mechanism open for causal analysis.

Identify the contract that distinguishes a legal intermediate state from a bad
one, citing a requirement, API guarantee, or correctness rule. State the expected
value or ordering and when the obligation takes effect and ends. A queued old
timer can be legal even when running it against a new owner's grant would violate
the ownership contract. The first empty lookup may be several steps later.

For example, `F(r) == ~(Admitted(r) ~> Terminal(r))` describes an execution
where a particular admitted request never reaches a terminal outcome. Define
which outcomes are terminal for that API and identify the request across events.

| Symptom | Possible objective |
| --- | --- |
| Committed data disappears | An acknowledged write is later absent when the durability contract requires it. |
| A request hangs | An admitted request stays pending forever under the justified fairness assumptions. |
| Memory grows continuously | Resource use exceeds a stated bound, or grows without bound if that is the actual claim. |
| Two nodes become leaders | Distinct active leaders have the same term. |
| A stale value is returned | A read violates the consistency guarantee applicable to that client and revision. |

A finite timeout supports a finite delay observation. Bounded TLC can witness a
resource threshold crossing. Record separately any stronger liveness or unbounded
growth claim and the assumptions or reasoning it would require.

**Handoff.** Add the objective and its interpretation to the case note. Identify
which observations constrain the search as `E(trace)` and any ambiguities that
could change what counts as a failure. Stage 4 can bind the vocabulary to model
variables once the dependency scope is known.
