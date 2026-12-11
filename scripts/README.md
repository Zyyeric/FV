# Standalone verification commands

Run `python3 scripts/setup.py` once to download the official TLA+ 1.8.0 and
CommunityModules 202611060952 JARs, verify their pinned SHA-256 checksums, and
link the checkout as `~/.claude/skills/fv` (or `$CLAUDE_CONFIG_DIR/skills/fv`).
Needs Python 3.10+, Bash, Git and Java 11+ already installed;
missing runtimes produce installation guidance. No pip packages are required.

Run `python3 scripts/doctor.py` to check runtimes plus one tiny TLC model with an
expected violation, a CommunityModules operator and JSON counterexample export
(`-dumpTrace json` and `-noGenerateSpecTE`). It does not install anything.
Both commands accept `--out <fresh-directory>` to retain evidence and exit `0` on
success, `2` when blocked/incomplete. Default evidence goes to a printed
temporary directory. Setup reuses existing JARs and fails if they do not work.

Tools use `${XDG_CACHE_HOME:-$HOME/.cache}/fv/tla2tools.jar` by default. Set `TLA2TOOLS`
to override the JAR path (also the download destination for setup), optionally
`JAVA` to the Java executable. Users of the old `~/fv-harnesses/tools/tla2tools.jar`
default can keep that installation by exporting `TLA2TOOLS` explicitly.
Setup also installs `${XDG_CACHE_HOME:-$HOME/.cache}/fv/community/CommunityModules-deps.jar`.
Commands automatically add it to the classpath when present. `COMMUNITY_MODULES`
overrides its path, including setup's download destination. An explicitly selected
missing file is an error; standard-module-only verification can run without the
default CommunityModules JAR. Doctor checks both tools using its single smoke model.
Use [official releases](https://github.com/tlaplus/tlaplus/releases); retain the JAR
hash recorded in results for reproducibility. From another repository or a skill
installation, use absolute paths to FV's scripts and keep project artifacts in the
target repository.

## Script responsibilities

Each command has its own implementation and `--help`.

| Script | Responsibility | Primary skill |
|---|---|---|
| [check_syntax.py](check_syntax.py) | SANY syntax and semantic checks | formal-modeling |
| [accept_spec.py](accept_spec.py) | Record approval and protect specification definitions | spec-review-user |
| [collect_traces.py](collect_traces.py) | Collect real executions with source provenance | model-convergence support |
| [check_traces.py](check_traces.py) | Generate adapters and validate one complete trace | model-convergence support |
| [check-incident.sh](check-incident.sh) | Run one evidence-constrained TLC search and print its verdict and results path | failure diagnosis |
| [run_tlc.py](run_tlc.py) | TLC execution, coverage and verdict interpretation | bug-hunting |
| [run_checks.py](run_checks.py) | Execute declared checks and record suite evidence | shared suite execution |
| [check_convergence.py](check_convergence.py) | Convergence and repair gates; `--out` runs fresh checks first | model-convergence, bug-solving |
| [package_regression.py](package_regression.py) | Generate and verify a regression skill | package-regression |

`run-tlc.sh` is the shell entry point for run_tlc.py. `common.py` contains shared
JSON/process/Java helpers; `evidence.py` handles artifact and source snapshots.
All Python and shell utility files are fingerprinted,
so changing any verification dependency invalidates prior evidence. Spec generation
and elicitation are performed by the host agent.

All paths below are examples to replace with project paths. Relative paths inside
a manifest resolve against its directory; source.root resolves from there too.
Commands in checks run from source.root. Use a fresh output directory for each run.

```sh
python3 scripts/check_syntax.py --spec .fv/ledger/Ledger.tla --out .fv/ledger/evidence/syntax-1
scripts/run-tlc.sh --spec .fv/ledger/MC.tla --config .fv/ledger/MC.cfg \
  --require-property Safe --timeout 120 --out .fv/ledger/evidence/baseline-1
python3 scripts/collect_traces.py --source . --source-file src/ledger.py \
  --source-file tests/trace_ledger.py --timeout 60 \
  --out .fv/ledger/evidence/traces/normal.ndjson -- python3 tests/trace_ledger.py
python3 scripts/accept_spec.py .fv/ledger/manifest.json \
  --by agent --review .fv/ledger/review.md --property Safe
python3 scripts/check_traces.py .fv/ledger/manifest.json normal --out .fv/ledger/evidence/trace-1
python3 scripts/run_checks.py .fv/ledger/manifest.json --out .fv/ledger/evidence/run-1
python3 scripts/check_convergence.py .fv/ledger/manifest.json --results .fv/ledger/evidence/run-1/results.json
python3 scripts/package_regression.py .fv/ledger/manifest.json \
  --results .fv/ledger/evidence/run-1/results.json --out .claude/skills/verify-ledger
```

`accept_spec.py` records supplied review evidence. For user-intent work and
incident scopes, first obtain explicit user approval and use `--by user`. Every
property option may be repeated. Accepted properties must be top-level definitions
in the primary model. Their complete definition bodies and spec.md are hashed.
Record baseline bounds and assumptions in spec.md; review transitive property
helpers for semantic changes. Hashes cannot establish semantic equivalence or
authenticate approval text.

`run_tlc.py` supports these modes:

| Mode | Successful result | Other results |
|---|---|---|
| check | PROPERTY_PASS, completed bounded exploration | PROPERTY_VIOLATION or INCOMPLETE |
| witness | WITNESSES_REACHED, every enabled Witness_* violated and exploration complete | WITNESS_MISSING or INCOMPLETE |
| simulate | SAMPLED_NO_VIOLATION after `--samples` finite runs of `--depth` | PROPERTY_VIOLATION or INCOMPLETE; never exhaustive |
| trace | CONFORMANT_OBSERVED, completion invariant violated | TRACE_REJECTED only after completed exploration, otherwise INCOMPLETE |
| incident | INCIDENT_MATCH, with a TLC witness for NoIncidentMatch | NO_MATCH_WITHIN_BOUNDS after exhaustive search, otherwise INCOMPLETE |

Exit codes: `0` successful operation/expected suite outcomes/accepted gate; `1`
finding, unexpected verdict or unmet convergence conditions; `2` execution/input
failure, incomplete result or blocked gate. An expected mutation violation exits
`1` from `run_tlc.py` but counts as expected in a suite. Unexpected violation properties do
not count. `check_convergence.py` is required after `run_checks.py` (or use
`check_convergence.py <manifest> --out <fresh-directory>` to run both): matching expectations alone is not
convergence. SANY checks both output and process status. Every subprocess has a
wall timeout; process groups are terminated on timeout. Raw logs and JSON results
are retained. Tool errors, empty output, partial exploration and timeouts fail closed.

## Manifest

A project maintains `.fv/<project>/manifest.json`. See the working generated example
from `tests/e2e.py` and its output `source/.fv/counter/manifest.json`. Minimal structure:

```json
{
  "version": 1,
  "project": "ledger",
  "workflow": "agent-driven",
  "stage": "model-convergence",
  "model": "Ledger.tla",
  "source": {"root": "../..", "files": ["src/ledger.py", "tests/trace_ledger.py"]},
  "inputs": ["spec.md", "mapping.json", "harness/collect.sh"],
  "required_actions": ["Reserve", "Release"],
  "required_scenarios": ["normal", "timeout"],
  "audits": {"source": "source-audit.md", "atomicity": "source-audit.md", "dependencies": "dependencies.json"},
  "discrepancies": [],
  "classifications": [],
  "limitations": ["Two clients; crash recovery not modeled"],
  "checks": [
    {"id": "baseline", "kind": "baseline", "mode": "check", "spec": "Ledger.tla", "config": "MC.cfg", "properties": ["Safe"], "expect": "pass"},
    {"id": "witnesses", "kind": "witness", "mode": "witness", "spec": "Ledger.tla", "config": "Witness.cfg", "witnesses": {"Witness_Reserve": "Reserve", "Witness_Release": "Release"}, "expect": "reached"},
    {"id": "mutant", "kind": "mutation", "mode": "check", "spec": "Mutant.tla", "config": "Mutant.cfg", "properties": ["Safe"], "expect": "violation", "violates": "Safe"},
    {"id": "normal", "kind": "trace", "mode": "trace", "spec": "Ledger.tla", "config": "TraceConstants.cfg", "mapping": "mapping.json", "trace": "evidence/traces/normal.ndjson", "provenance": "evidence/traces/normal.provenance.json", "scenario": "normal", "expect": "accepted"},
    {"id": "corrupt", "kind": "negative-trace", "mode": "trace", "spec": "Ledger.tla", "config": "TraceConstants.cfg", "mapping": "mapping.json", "trace": "evidence/traces/corrupt.ndjson", "expect": "rejected"}
  ]
}
```

This illustration intentionally still needs a timeout scenario check to satisfy
required_scenarios. Create all declared checks before running the gate. `accept_spec.py`
adds `accepted.spec_sha256`, per-property `{file, sha256}`, and review
`{path, sha256, by}`. The evidence review file must exist before acceptance.

TLC checks default to 15 minutes each. Set `"timeout": 3600` on a manifest
check for a one-hour run, or pass `--timeout 3600` to `run_tlc.py`.
TLC results record the effective limit in `timeout_seconds` and whether it
expired in `timeout`. Manifest command checks default to 60 seconds.
Simulation also takes `depth` and `samples`. Add hunt checks using kind
`hunt` with mode `check` or `simulate`.
For exact liveness-violation attribution, enable one temporal property per config;
TLC may not name which one failed when several are enabled.
Expected outcomes are pass, violation, reached, accepted, rejected, no_violation,
and success (bounded real commands). Real reproduction/regression checks use:

```json
{"id":"regression", "kind":"regression", "mode":"command", "command":["python3","tests/test_ledger.py"], "timeout":60, "expect":"success"}
```

Commands must assert the intended observable outcome, not merely execute a program.
List their scripts, fixtures and relevant source in source.files/inputs. Source scope
is explicit: unlisted external dependencies are not automatically discovered. Include
all relevant files, or record the precise limitation. Scoped file hashes include
uncommitted and untracked files; the source snapshot includes the real git base SHA
and scoped binary diff hash. A source repository must have an actual base commit.

Snapshot dependencies include the manifest, declared inputs, spec.md, primary model,
check configs, trace mappings, traces/provenance, audits, classification evidence and
all sibling `.tla` modules of checked models. External TLA modules must be copied
alongside the model or explicitly versioned as declared inputs/tool dependencies.
All project artifacts must reside within the manifest directory. Changes invalidate
the whole suite.
Each result records command, tool hashes, log and log hash; results.json holds the
shared source/artifact snapshot plus verifier and tool JAR hashes. The stage field
records the current workflow step.

A baseline or hunt violation can converge only if expected exactly and classified C:

```json
{"check":"baseline", "property":"Safe", "class":"C", "evidence":"bugs/F1/triage.md"}
```

Put it in classifications; set the check's expect to violation and violates to Safe.
A/B violations remain incomplete until resolved. Findings are not suppressed to force
a property pass. All declared checks must have their expected verdict; every required
action/scenario, witness, mutation target and enabled baseline property must be
covered. Audits must contain source/atomicity evidence. Any discrepancy blocks the
gate. Set `blocked` to a concrete unavailable prerequisite to emit BLOCKED.

## Trace format and adapter

`collect_traces.py` saves stdout/stderr as the raw trace and writes matching `.provenance.json`
with source identity, command and trace hash. Send diagnostic messages elsewhere;
non-JSON output is rejected. Emit one NDJSON object per atomic observation:

```json
{"seq":0,"action":"Init","state":{"value":0},"operation":"init","thread":"main","outcome":"ok","params":{}}
{"seq":1,"action":"Increment","state":{"value":1},"operation":"op-1","thread":"main","outcome":"ok","params":{}}
```

Sequence numbers start at 0 without gaps. Require an initial observation and at least
one transition. Every event records exactly the mapped state variables, actual
operation/thread/outcome and parameters. Booleans, integers, ASCII strings, lists and
nonempty string-keyed records map to TLA+; unsupported values need a documented
abstraction. Empty params are allowed. Do not infer an order absent from the real
implementation. Isolate instrumentation and collect inside the true atomic boundary.

Mapping example:

```json
{"variables":["value"],"actions":{"Increment":"Increment","Add":"Add(event.params.amount)"}}
```

Action expressions are reviewed TLA+ code, not inferred from event names. State
comparisons constrain every observed post-state. TraceConstants.cfg contains only
CONSTANT(S) assignments/overrides. Generated `Trace.tla`, `Trace.cfg`, `TraceData.tla`
and a snapshot of model modules live under each trace result's `model/` directory.
The adapter extends the primary model and consumes exactly one event per step.
`TraceNotFullyMatched` must be violated to accept; matching a prefix cannot pass.
A rejected result reports the first unmatched event (one-based, including Init).
Correctness invariants run separately, so a faithful trace may exhibit a real bug.

There are no implicit silent transitions. Model legitimately hidden work through a
reviewed bounded abstraction/action expression, with justified guards and unchanged
observed variables where appropriate. General partial-order trace search, arbitrary
internal-step closure, and automatic model-to-code scheduling are not implemented.
Where APIs support schedules, translate actual TLC JSON counterexamples to tests;
`tests/e2e.py` demonstrates that path and retains the resulting schedule.

## Dependency audit

Every discovery or diagnosis run reviews the relevant caller/callee contracts,
including reuse of an accepted model. Add `audits.dependencies` to an existing
version 1 manifest and rerun its checks. The audit is fingerprinted with the source
and model. Each row links to entries in `source.files` and `required_actions`.

```json
{"scope":"Reservation ownership across timeout and reuse","contracts":[
  {"caller":"release", "callee":"timer.cancel", "requires":"Caller owns the old lease",
   "provides":"Cancellation may leave an enqueued callback pending",
   "enforcement":"timer.py:42 checks the queue state. ledger.py:81 clears by slot id.",
   "sources":["ledger.py","timer.py"], "actions":["Release","DeliverTimeout"]}
]}
```

For a genuinely self-contained scope, supply `"contracts":[]` and a
`no_boundaries` explanation of the callers and consumers examined. Source review
establishes the meaning of each row and the coverage of the audit.

## Incident search

Write a case module beside the primary model and extend its transitions. For a
state symptom alone, enable `INVARIANT NoIncidentMatch` defined as the negation
of that symptom. For partial evidence, copy [IncidentSearch.tla](../templates/IncidentSearch.tla)
beside the model and instantiate it as in [ReservationIncident.tla](../tests/fixtures/reservation/ReservationIncident.tla).
List the observed facts including the symptom, the facts visible in each state,
and any evidenced strict predecessor relations. Independent facts may coincide
or arrive in either order. Use event identities when matching distinct occurrences.
The monitor remembers earlier facts as ordinary unobserved system steps run.
Use a dedicated `PROPERTY NoIncidentMatch` with the original justified fairness
and a reviewed temporal formula for a genuine liveness symptom.

Register the wrapper, config and case evidence in the manifest. For a safety
candidate, list the independently accepted state predicates that should hold
along the witness. The slot-loss check records the ownership requirement alongside its predicate.

```json
{"id":"slot-loss","kind":"incident","mode":"incident","spec":"ReservationIncident.tla",
 "config":"Queued.cfg","expect":"searched",
 "state_contracts":{"KeepsB":"After the grant, B owns the slot until release or expiry."}}
```

In the case module, define a trace view that preserves the original variables
and evaluates the actual accepted predicates. Use `ALIAS CaseView` in the
case config. TLC evaluates this view when it emits a witness. Keep
`NoIncidentMatch` as the search property so the witness reaches the later symptom.

```tla
CaseView == [owner |-> owner, queued |-> queued, grantedB |-> grantedB,
             seen |-> seen, emptyLookup |-> emptyLookup, fvContracts |-> [KeepsB |-> KeepsB]]
```

Show the user the case scope in `spec.md`, including the possible origins,
reviewed contracts, fault evidence, and any consequence-only controls. An
optional `scope` field can point to a case note listed in `inputs`. Record
their explicit response in a review file, then accept the spec with `--by user`
and all applicable `--property` arguments. Existing incident manifests need
this approval on upgrade or reuse. The recorded scope covers the selected
model, local TLA+ modules, config, contract audit, source scope, actions and
case note. An updated timeout can reuse that approval.

```sh
scripts/check-incident.sh .fv/ledger/manifest.json slot-loss .fv/ledger/evidence/case-1
```

On a match this command prints `status: CAUSE_NOT_DIAGNOSED` and
`search_status: INCIDENT_MATCH`. Scripts consuming the raw TLC verdict can read
`search_status` or the individual result in `results.json`. `first_divergence`
identifies the previous state, the earliest state on this witness that violates
a declared contract, and the requirement it breaks. State numbers refer to the
retained `counterexample`. A null predecessor means the trace started bad. If
the contracts hold throughout or an observation is missing, FV records that
limitation. For a pure liveness failure it points to the cycle when available.
Exit 0 means a model witness matched. Exit 1 means the search completed without
a match within the declared bounds. Exit 2 means incomplete or invalid evidence.
A full suite accepts either completed search outcome for `expect: searched`.
The diagnosis report links the breach to its enabling operation, implementation
replay, control and incident evidence. Only independent implementation traces
count toward trace conformance.

## Repair evidence

For each repair add a repairs entry. Files are declared in inputs and preserved:

```json
{
  "original_model":"bugs/F1/original/Ledger.tla",
  "counterexample":"bugs/F1/original/cex.json",
  "patch":"bugs/F1/patch.diff",
  "root_cause":"bugs/F1/root-cause.md",
  "candidate_checks":["candidate-safety", "candidate-liveness"],
  "reproduction_checks":["original-repro-now-fixed"],
  "regression_checks":["regression"],
  "conformance_checks":["normal", "timeout"],
  "mutation_checks":["mutant"],
  "reversal_check":"repair-removed"
}
```

The referenced checks must pass with the appropriate verdicts. `reversal_check`
must name a TLC check with verdict `PROPERTY_VIOLATION`; a real-code reversal
command belongs in `regression_checks` as additional evidence. If reversal is
infeasible, replace reversal_check with reversal_limitation explaining why. Relevant
safety/liveness coverage and whether the patch implements the candidate remain
source/model audit responsibilities. The gate verifies declared evidence, not the
truth of human-written root-cause prose. No repair is automatically merged.

## Packaging

`package_regression.py` requires convergence, copies all declared artifacts plus the standalone
scripts, generates verify-project/SKILL.md and freshly runs the suite/gate there.
The source-root path is adjusted to the same source checkout. On another machine,
point it at the real checkout and regenerate traces/evidence. Reproduction commands
remain those of the target repository. Keep the generated validation.json and logs.
