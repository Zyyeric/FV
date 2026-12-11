# FV: agentic specification-driven development

FV is a manually invoked Claude Code skill that helps a coding agent turn requirements into verified software using TLA+ and TLC:

**spec.md → primary TLA+ model → model convergence → bug hunting → bug solving → reusable regression verification.**

The host agent analyzes the target and runs the skills in the selected workflow.
Skills that need a deterministic check link to the corresponding terminal command.

## Workflows

- **[Agent-driven](workflows/agent-driven.md):** analyze an existing subsystem,
  generate evidence-backed spec.md, model actual behavior with source annotations,
  converge the model, hunt/reproduce bugs, validate repairs, and package verification.
- **[User-intent-driven](workflows/user-intent-driven.md):** elicit spec.md, iterate
  with the user until explicit approval, formalize intended behavior, implement it,
  establish conformance, and use the same downstream convergence/hunt/repair tools.
- **[Failure diagnosis](workflows/diagnose.md)** runs seven internal skills on
  demand. They collect incident evidence, formalize the symptom, trace causal
  dependencies, build or adapt the reference model, search under the evidence,
  refine candidate explanations, and assess root cause. The user approves the
  causal scope before search. For a safety witness, FV can locate the first
  violation of a reviewed contract before the symptom appears. The case report
  explains how the implementation crossed that boundary and how the failure
  propagated, or records that the cause remains open.

`/fv` honors an explicit workflow selection. A request to explain an observed
incident selects diagnosis. Existing-code verification selects agent-driven and
desired-software development selects user-intent-driven.

```text
/fv agent-driven: Verify the reservation timeout and reuse logic in src/ledger.py.
/fv user-intent-driven: Build a reservation service that never allocates one slot to two active clients.
/fv diagnose: Reservation B was granted and then disappeared before its expiry.
```

## Install in Claude Code

Clone FV and run setup:

```sh
git clone https://github.com/Zyyeric/FV.git
cd FV
python3 scripts/setup.py
```

Setup downloads and checks the verification tools, then links
`~/.claude/skills/fv` to this checkout. If you use `CLAUDE_CONFIG_DIR`, the link
is created under that directory's `skills/` instead. An unrelated existing skill
is never overwritten. Keep the checkout in place; `git pull` updates the installed skill.

Start a new Claude Code session in your target repository:

```sh
cd /path/to/target-repository
claude
```

Then invoke `/fv <task>`. This is the only public skill. It starts only when you
invoke it; internal stages are read as files when needed. There are no automatic
hooks. This uses Claude Code's
[invocation controls](https://code.claude.com/docs/en/skills#control-who-invokes-a-skill).

Setup requires Python 3.10+, Bash, Git and Java 11+ on the host. It downloads the
official TLA+ 1.8.0 and CommunityModules 202611060952 JARs, verifies their pinned
SHA-256 checksums, then runs doctor. Missing host runtimes produce installation
guidance and a nonzero exit. FV has no pip dependencies.
The JARs are cached under `${XDG_CACHE_HOME:-$HOME/.cache}/fv/` as `tla2tools.jar`
and `community/CommunityModules-deps.jar`, outside the checkout. All verification
commands use them automatically. `TLA2TOOLS` and `COMMUNITY_MODULES` override the
respective paths; `JAVA` overrides the Java executable. Existing JARs are checked
and reused, never overwritten. To replace a broken JAR, remove it deliberately or
select a fresh override path.

Download checksums ensure the files match the selected release assets, detecting
corrupt downloads or changed assets at the same URL. They are checked only for new
downloads; existing user-supplied tools are validated by doctor. Verification
results record the actual JAR hashes separately so tool changes invalidate evidence.

Doctor checks the host runtimes and runs one tiny TLC model with an expected
violation to verify CommunityModules loading and JSON counterexample export.
It exits `0` only when all checks pass, otherwise `2`; it never downloads tools.
Both commands accept `--out <fresh-directory>` and retain raw logs, the smoke model
and `report.json` (default: a temporary directory printed
in the result). During `/fv`, the agent runs these commands from the installed
skill when needed. Setup needs network access only for missing JARs.

Direct skill installation follows [gstack](https://github.com/garrytan/gstack), with
prerequisite download/check commands informed by
[Specula's setup](https://github.com/specular-org/Specular/blob/main/scripts/infra/setup.sh).
CommunityModules supplies additional operators for generated models and is included
by default. Standard-module-only verification can still run without it.

To uninstall a setup-created link, remove `~/.claude/skills/fv` with `unlink`.
Other agents can read [SKILL.md](SKILL.md) directly; relative links resolve within
the checkout. Bundled scripts run from that checkout, while generated `.fv/`
artifacts belong in the target repository.

## Artifacts and assurance

Discovery traces each property across components with [dependency analysis](skills/dependency-analysis/SKILL.md).
Diagnosis works backward from the symptom with [causal dependency analysis](skills/causal-dependency-analysis/SKILL.md).
Both review caller and callee obligations, their enforcement and relevant
shared state on each run. Map those behaviors to the reusable primary TLA+ model.
Case-specific `.tla` wrappers and `.cfg` files describe the scenario, observations
and bounds. A cancellation contract that allows a queued callback to run after
slot reuse can produce a different verdict from one that drains it.

`spec.md` is the human-readable source of intended behavior: requirements, evidence,
legal/illegal examples, assumptions, constraints and failures. `<project>.tla` is the
single primary formal model: states, guarded actions, transitions and properties.
Checking wrappers, trace adapters and repair snapshots are not competing specifications.

Keep generated artifacts under `.fv/<project>/`: spec.md, primary TLA+ module,
MC.cfg/MC.tla and hunt configs, evidence/traces, conformance logs, mutants,
original/candidate bug evidence, and manifest.json. Source annotations identify
`file:line`, actual base commit and worktree diff identity for uncommitted changes.
Never invent a commit. A separate mapping.md is optional.

Model convergence checks whether **real implementation traces** can be explained
by the formal transitions and observed state. Generated Trace.tla/Trace.cfg adapters
require complete trace consumption; prefix matches cannot pass. Corrupted traces,
action witnesses and property mutations calibrate the model. Source/atomicity audits
and baseline TLC checks complete the loop. Results distinguish observed conformance,
model calibration, property passes/violations, incomplete work and blocked prerequisites.

The convergence gate requires declared coverage, enabled properties, classified
violations, protected accepted definitions, trace provenance and consistent versions.
Source/model/configuration changes invalidate evidence. A faithful model can expose
a genuine code bug and still converge; it must retain the property violation.

Bug hunting explores targeted fault/interleaving configurations and reproduces
findings through actual code. Bug solving tests candidate model transitions against
the original properties before patching an isolated worktree, then reruns reproduction,
regression, conformance and TLC checks. It produces a reviewable patch, never an
automatically merged repair. Changes to approved user intent return to user review.

Observed traces are evidence only for exercised behavior. TLC passes are exhaustive
only within the chosen finite bounds and assumptions. Simulation is sampled exploration.
Audits and approval provenance still require responsible agent/user review. FV does
not prove universal implementation conformance or automatically discover complete scope.

## Execute and rerun

See [scripts/README.md](scripts/README.md) for prerequisites, the full manifest/trace
schema, command examples, exit codes and limitations. All utilities
use Python's standard library and shell commands; tools record raw output and hashes.

```sh
python3 scripts/setup.py  # once, or export TLA2TOOLS=/absolute/path/to/tla2tools.jar
python3 scripts/check_convergence.py --help
python3 scripts/check_convergence.py .fv/project/manifest.json --out .fv/project/evidence/run-1
```

`package_regression.py` creates a self-contained verify-project skill, copies declared verification
artifacts, and reruns them from the packaged location. Future agents compare mapped
source revisions, refresh real traces and source annotations, and rerun suite plus
gate before accepting new evidence. Hash changes cannot be cleared just by editing
a recorded version. Use fresh output directories to preserve earlier evidence.

## Harness end-to-end tests

```sh
python3 tests/e2e.py --out .fv-test-output/run-1
```

This creates an isolated git repository, executes a real Python counter, runs actual
SANY/TLC checks and leaves report.json, raw logs, traces, provenance, a generated
verification skill and an executable model-derived schedule. It tests positive and
negative conformance, mutation/witness calibration, model-guided reproduction and
repair, stale evidence, protected requirements, tool failures, and workflow approval gates.
The counter is a fixed harness fixture. Skill effectiveness is evaluated through
agent execution on realistic repository tasks.
See [tests/README.md](tests/README.md) for failure scenarios.

The convergence method is informed by [Specula](https://arxiv.org/abs/2607.25333),
and real-trace conformance techniques described
in [Validating Traces of Distributed Programs Against TLA+ Specifications](https://arxiv.org/abs/2404.16075)
and MongoDB's [eXtreme Modelling](https://arxiv.org/abs/2006.00915). Models and traces
remain target-specific; unsupported scenarios must be recorded as coverage limitations.
