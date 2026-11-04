# fv: a verification harness for agents

`/fv` is a Claude Code skill that verifies a promise made by real code using TLA+:

scope → spec → **sanity** (model-check the spec itself: actions taken, witnesses reached, mutations fail, A/B/C triage) → trace validation (L2) → hunt → replay on the real software → report.

It never edits product code. It never weakens a property to make it pass. Every finding is labeled CONFIRMED, MODEL-ONLY, or REFUTED.

- Skill: `skills/fv/SKILL.md`. Contract: `skills/fv/principles.md`. Phases: `skills/fv/phases/`.
- TLC wrapper: `skills/fv/scripts/fv-tlc`. Run it with no arguments for usage.
- Install: `ln -sfn "$PWD/skills/fv" ~/.claude/skills/fv`
- Needs: Java 11 or later (`JAVA`), `tla2tools.jar` (`TLA2TOOLS`), and, for trace validation, `CommunityModules-deps.jar` (`COMMUNITY_MODULES`).

It draws on pstack's formal-verification skills (verification that can fail, honest scope, sync commits) and Specula (trace validation, A/B/C triage, the convergence loop).
