# fv

`/fv` is a Claude Code meta-skill for verifying real code with TLA+. It runs gated stages (scope → tooling → spec → sanity → trace → hunt → replay) and then generates a project skill, `verify-<area>`, inside the repo, which reruns the check with the repo's own tooling. Each stage has rules against reward hacking and local minima.

- Install: `ln -sfn "$PWD/skills/fv" ~/.claude/skills/fv && ln -sfn "$PWD/skills/fv-trace" ~/.claude/skills/fv-trace` (`fv-trace` is the L2 trace-validation stage)
- Needs: Java 11 or later (`JAVA`), `TLA2TOOLS`, and `COMMUNITY_MODULES` for traces.
- MCP server (required; it is the only way the skills run TLA+): `claude mcp add --scope user fv -- uv run -q --with 'mcp>=1.28.1,<2' python "$PWD/mcp/server.py"`. Tools: `fv_sany`, `fv_start`, `fv_wait`, and `fv_check_all`.
