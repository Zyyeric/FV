---
name: causal-dependency-analysis
description: Trace an incident symptom through component contracts to identify competing mechanisms and the observations that would distinguish them.
user-invocable: false
disable-model-invocation: true
---

# Causal dependency analysis

Start with the failure objective and the confirmed observations from the case
note. Work backward from the state change to its writers, or from missing
progress to the action that should have advanced it. Follow upstream callers,
downstream callees, callbacks, concurrent operations, recovery paths and indirect
access to shared state wherever they can enable or prevent the symptom.

Trace each plausible path forward on the incident revision. Identify the
trigger, the required ordering and the effect visible to the caller. Check
which guards or recovery actions could interrupt that sequence. Record what
each caller assumes, what the callee requires and provides, and where the code
enforces those obligations in the shared [contract audit](../../scripts/README.md#dependency-audit).
Keep unknown behavior open when source or incident evidence is missing.

For each candidate, work back from the first observable error to the earliest
contract breach its data or control flow depends on. Identify the last state
known to satisfy that contract, the operation and guards that could cross it,
and the path from the resulting state to the symptom. An earlier event can
enable a later breach while remaining legal itself. Keep competing writers or
unordered events separate when the evidence cannot place them.

For example, if B's reservation disappears, A's timeout might have remained
queued after reassignment. Check whether cancellation drains the queue and
whether expiry checks the owner. If B's own expiry could also clear the slot,
the lease ID on the callback that cleared it would distinguish the two paths.

**Handoff.** In the case report, list each distinct mechanism, the evidence for
and against it, and an observation or test that would distinguish it. Give
reference modeling the components, shared state and action boundaries needed
to represent or exclude those paths. Refresh `manifest.audits.dependencies`
on model reuse. For a new model, carry proposed actions into stage 4 and bind
the audit to the actual model actions there.
