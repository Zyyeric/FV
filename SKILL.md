---
name: fv
description: Verify existing code, develop approved behavior, or diagnose an observed failure with TLA+ and TLC.
disable-model-invocation: true
argument-hint: "[agent-driven | user-intent-driven | diagnose]: task"
---

# /fv

Start only when the user explicitly invokes this skill. The request is: $ARGUMENTS

Resolve bundled files from `${CLAUDE_SKILL_DIR}` (or this file's directory when
read outside Claude Code), not from the target repository. Keep the working
directory and `.fv/` output in the user's target repository. Use absolute paths
to bundled scripts. Before verification, run `python3 "${CLAUDE_SKILL_DIR}/scripts/doctor.py"`.
If prerequisites are missing, run `python3 "${CLAUDE_SKILL_DIR}/scripts/setup.py"`
to download the TLA+ tools; follow its runtime installation guidance if blocked.

Primary verification script: [check_convergence.py](./scripts/check_convergence.py). Validate recorded evidence before resuming a verification stage.

Honor an explicitly selected workflow. Use [failure diagnosis](./workflows/diagnose.md)
when the user invokes `/fv diagnose` or explicitly asks FV to explain an observed incident.
Otherwise, an existing codebase/subsystem
selects [agent-driven](./workflows/agent-driven.md); a request to build desired
behavior selects [user-intent-driven](./workflows/user-intent-driven.md). For a
mixed request choose according to whether existing behavior or approved new intent
is authoritative; clarify only if that distinction materially changes the work.

Read and execute the selected workflow, reading each linked subordinate SKILL.md
as a file at its stage. These internal stages are hidden from skill invocation.
Use the host agent to inspect, implement and repair code. Execute verification
with the standalone commands in [scripts/README.md](./scripts/README.md).

Keep `.fv/<project>/manifest.json` with workflow, stage, source scope, artifact
hashes, approval evidence, checks and dependencies. Use `spec.md` for the human
requirements and one primary `<project>.tla` for the formal specification. Checking
wrappers and isolated candidate snapshots are allowed; competing maintained models
are not. Inline source annotations normally suffice; do not require mapping.md.

Review caller/callee contracts on every run, including reuse of a converged model.
Use [dependency analysis](./skills/dependency-analysis/SKILL.md) for a verification
property and [causal dependency analysis](./skills/causal-dependency-analysis/SKILL.md)
for an incident. Obtain explicit user approval of the incident scope, including
the origin of the first contract breach. Treat the TLC witness as input to the
root cause investigation.

Advance on the selected workflow's acceptance conditions. Persist the stage and
evidence after each gate. For diagnosis, track stage handoffs in the case report
and use the case search's input snapshot and raw results. Validate model convergence
evidence with `check_convergence.py`. Resume at the earliest affected stage.
Use [templates/report.md](./templates/report.md) for the final verification report.
Absent evidence is not a pass. Requirement changes in the user-intent workflow
return to user review.
