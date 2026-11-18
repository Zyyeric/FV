# FV: agentic specification-driven development

FV helps a coding agent turn requirements into verified software using TLA+ and TLC:

**spec.md → primary TLA+ model → model convergence → bug hunting → bug solving → reusable regression verification.**

Each verification responsibility has a dedicated script; executable skills link directly to
the script they use. The host agent analyzes and writes code. FV supplies reusable skills, two workflows,
and deterministic terminal tools.

## Two workflows

- **[Agent-driven](workflows/agent-driven.md):** analyze an existing subsystem,
  generate evidence-backed spec.md, model actual behavior with source annotations,
  converge the model, hunt/reproduce bugs, validate repairs, and package verification.
- **[User-intent-driven](workflows/user-intent-driven.md):** elicit spec.md, iterate
  with the user until explicit approval, formalize intended behavior, implement it,
  establish conformance, and use the same downstream convergence/hunt/repair tools.

`/fv` honors an explicit workflow selection; otherwise existing-code verification
selects agent-driven and desired-software development selects user-intent-driven.

```text
/fv agent-driven: Verify the reservation timeout and reuse logic in src/ledger.py.
/fv user-intent-driven: Build a reservation service that never allocates one slot to two active clients.
```

The framework's three principal directories are workflows/, skills/, and scripts/.
Tests provide an executable example. To install for a host using ~/.claude/skills,
keep this checkout available and link its skills:

```sh
for skill in "$PWD"/skills/*; do
  ln -sfn "$skill" "$HOME/.claude/skills/$(basename "$skill")"
done
```

Create the host skill directory first if needed. Other coding agents can read the
same SKILL.md files or install them in their corresponding skill location. Start at
[skills/fv/SKILL.md](skills/fv/SKILL.md). Relative links resolve within this checkout.

## Artifacts and assurance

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
export TLA2TOOLS=/absolute/path/to/tla2tools.jar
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
TLA2TOOLS=/absolute/path/to/tla2tools.jar python3 tests/e2e.py --out .fv-test-output/run-1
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
