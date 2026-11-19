# Deterministic and end-to-end tests

Tests exercise the Python tools through their public CLIs with real Git, Java and
TLC. They retain `report.json`, commands, raw logs, models and counterexamples under
a fresh `--out` directory. No mocked model-checker verdicts or separate unit suite.

```sh
python3 tests/plugin_e2e.py --out .fv-test-output/setup-1
python3 scripts/setup.py
python3 tests/e2e.py --out .fv-test-output/verification-1
```

The installer suite downloads both official JARs into an isolated cache; it needs
network access. The verification suite uses the normal cache or `TLA2TOOLS` and
`COMMUNITY_MODULES` overrides.

| Suite | Coverage retained |
|---|---|
| `plugin_e2e.py` | Fresh/repeated setup, standalone doctor, both JARs and path overrides, missing Java/tools, corrupt or incompatible JARs, preservation of existing files, paths with spaces and execution from another repository. |
| `e2e.py`: deterministic tools | SANY success/failure; TLC pass, safety/liveness violations, witnesses, mutations, simulation and timeout; complete/corrupt/empty/missing traces; initial-state and later-state divergence. |
| `e2e.py`: evidence gates | Edited/missing/duplicate results, changed logs, stale source/configuration/trace provenance/verifier, disabled properties, incomplete coverage, protected requirements and explicit-user approval. |
| `e2e.py`: full workflow | Real counter execution → traces → convergence → model-derived bug reproduction → repair → packaged regression skill. Reject failed integration, unresolved discrepancies, source changes during verification and incomplete repairs. |

Each distinct failure scenario is retained. A generated skill's convergence command
covers its suite and gate together; rejected packaging exercises the gate it calls.
Successful verification is rerun when inputs change, not solely through another
wrapper. Setup's doctor results cover its tool checks without repeating each via
the standalone doctor command.

Validate plugin metadata separately with `claude plugin validate .claude-plugin/plugin.json`.
These tests verify deterministic tooling on a bounded serial-counter fixture.
They do not evaluate an agent's skill selection, model quality, or concurrent-system
reasoning; those require an agent run on a realistic repository task.
