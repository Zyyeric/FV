---
name: evidence-collection
description: Collect available incident evidence and identify what it establishes about the observed failure.
user-invocable: false
disable-model-invocation: true
---

# Evidence collection

Start the case note with the failure in the reporter's words and what they
observed. A description is sufficient. Use whatever additional evidence exists.

| Evidence | What it can establish |
| --- | --- |
| Failure description | The symptom as experienced by the reporter |
| Production logs | Recorded events and supported partial ordering |
| Stack traces | Active execution paths |
| Metrics | System conditions during the measured interval |
| Configuration | Deployed settings that affect behavior |
| Request history | Relevant inputs and operation identities |
| Source revision | Implementation semantics for the deployed version |
| Crash dumps | Captured internal state |

For each confirmed observation, cite its source and record relevant identifiers,
values and timing precision. Establish order from causality or a sufficiently
reliable clock. Treat an absent log entry as evidence only when recording
coverage warrants it. Distinguish the deployed revision from the checkout being
examined if their relationship is unknown.

**Handoff.** Give failure formalization the symptom, confirmed observations,
inferred conditions and unknowns. Leave unknown fields and ordering open to the
model. A description-only case records those gaps and advances.
