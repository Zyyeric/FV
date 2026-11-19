---
name: spec-generation
description: Analyze existing code, contracts, history and consumers to produce evidence-backed spec.md for FV.
user-invocable: false
disable-model-invocation: true
---

# Generate spec.md from an implementation

Inspect source and architecture, state ownership, component boundaries, producer/
consumer assumptions, synchronization, failure paths, documentation/API contracts,
tests, git history, historical defects/fixes and relevant protocol guarantees.
Find the promise where a break harms users and ordinary tests are least convincing;
state exclusions rather than silently choosing only easy properties.
When choosing a target, prioritize repeated, evidenced failure mechanisms in its
history and interactions left exposed by earlier fixes. Weigh severity, current
reachability and reproduction feasibility; raw issue counts alone are not a risk
ranking, and missing reports do not establish safety.

Within the chosen scope, map mutable state to its owners and all writers, including
callbacks and cleanup paths; search assignments and mutation sites before claiming
exclusive ownership. At each producer/consumer boundary, record the execution
contexts, handoff and synchronization, when data can be overwritten or reused, and
the preconditions the consumer relies on. Check which preconditions are enforced
and which depend on an external guarantee. Anchor these facts to file/line/revision;
label unverified transport, hardware and ordering assumptions explicitly.

Write `.fv/<project>/spec.md`. For each stable requirement ID include:
- Required observable behavior and why it is justified.
- Source/document/history evidence, with actual revision identifiers.
- One legal example and one violating example with observable harm.
- Assumptions, failure semantics, constraints and unresolved uncertainty.

Keep the relevant ownership and boundary evidence in this same spec.md. Explain
why the selected promises deserve verification, with concrete failure sequences,
existing defenses, and reasons for excluding other material candidates. Separate
new hypotheses from known defects; verify historical triggers and fixes against
the cited revisions rather than treating a closed issue as proof of a merged fix.

List important failure scenarios and interactions: crashes, stale messages,
concurrency, timeouts, generations and resource reuse where applicable. Record
available build, test, fault injection, controlled scheduling and tracing commands,
each exercised with a timeout, or mark the capability missing.

Quality-check within this skill: could each property fail, does evidence justify
it independently of today's implementation, and have relevant consumers been
considered? Existing code satisfying a property does not establish that it is the
right requirement. Resolve unsupported assumptions or explicitly limit scope.
For each hazardous transition and unchecked consumer precondition in scope,
identify the requirement that covers it or record the gap. Include legal edge
cases and the minimum participants/resources needed to expose each proposed
failure so later modeling does not silently exclude it. These are evidence-backed
scenarios; executable calibration is established during model convergence.
For a distributed scheduling boundary, include relevant pre-existing in-flight work
and who must service it. The minimum number of ranks with otherwise empty queues
may hide a wait cycle that occurs with one older operation.

Acceptance: spec.md is reviewable, evidence-backed and adequate to drive formal
properties and executable scenarios. Agent-driven generation is autonomous. Do not
create analyze-system, contract.md, brief.md or a mandatory independent review stage.
Later A/B/C evidence may send the workflow back here.
