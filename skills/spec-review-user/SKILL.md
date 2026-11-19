---
name: spec-review-user
description: Interactively review FV spec.md and record explicit user approval of its exact intended behavior.
user-invocable: false
disable-model-invocation: true
---

# Review with the user

Primary verification script: [accept_spec.py](../../scripts/accept_spec.py). Record the approved specification version and protected definitions.

Present the proposed spec.md clearly, explain consequences, and walk through legal
and violating examples. Ask about materially ambiguous behavior. Incorporate feedback
and repeat until the user explicitly approves the specification. Do not treat silence,
elapsed time, a model-checking pass, or an agent's judgment as user approval.

Record the approved spec.md SHA-256 and the actual approval text/session reference
in a review evidence file. This is approval evidence, not a second requirements
artifact. Once formal-modeling supplies property definitions, use `accept_spec.py`
with `--by user --review <evidence> --property <name>` for every accepted property.
The command records supplied evidence; it cannot authenticate a human's approval.

Acceptance: explicit approval corresponds to the current requirements hash, with no
unresolved material behavior. If later evidence requires changing the meaning of
an approved guarantee, return here before modifying that meaning. Source annotations
and semantics-preserving modeling improvements do not themselves require reapproval.
