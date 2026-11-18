---
name: fv
description: Route FV specification-driven development for existing code or user-described software, then execute shared TLA+/TLC verification and regression packaging.
---

# /fv

Primary verification script: [check_convergence.py](../../scripts/check_convergence.py). Validate recorded evidence before resuming a verification stage.

Honor an explicitly selected workflow. Otherwise, an existing codebase/subsystem
selects [agent-driven](../../workflows/agent-driven.md); a request to build desired
behavior selects [user-intent-driven](../../workflows/user-intent-driven.md). For a
mixed request choose according to whether existing behavior or approved new intent
is authoritative; clarify only if that distinction materially changes the work.

Read and execute the selected workflow, loading each subordinate skill at its
stage. Use the host agent to inspect, implement and repair code. Execute verification
with the standalone commands in [scripts/README.md](../../scripts/README.md).
No MCP server or extra agent orchestration is required.

Keep `.fv/<project>/manifest.json` with workflow, stage, source scope, artifact
hashes, approval evidence, checks and dependencies. Use `spec.md` for the human
requirements and one primary `<project>.tla` for the formal specification. Checking
wrappers and isolated candidate snapshots are allowed; competing maintained models
are not. Inline source annotations normally suffice; do not require mapping.md.

Advance only on the workflow's acceptance conditions. Persist stage and evidence
after each gate. On interruption read the manifest and raw results, compare source
and artifact versions with `check_convergence.py`, and resume at the earliest invalid stage.
Absent evidence is not a pass. Requirement changes in the user-intent workflow
return to user review. Keep this router lightweight; methodologies belong below.
