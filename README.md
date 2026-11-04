# fv

`/fv` is a Claude Code skill for verifying real code with TLA+. It uses gated stages (scope → spec → sanity → trace → hunt → replay → hand-off), with guards against reward hacking and local minima.

- Install: `ln -sfn "$PWD/skills/fv" ~/.claude/skills/fv`
- Needs: Java 11 or later (`JAVA`), `TLA2TOOLS`, and `COMMUNITY_MODULES` for traces.
