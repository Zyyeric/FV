# Principles

Every phase follows these. When one blocks progress, stop and tell the user. Do not bend it.

## Do not change the product

- Never edit, stage, or commit files in the user's checkout. Read the code there, and do all other work in `~/fv-work/<target>/`.
- Do instrumentation (L2) and reproductions (phase 6) in a disposable git worktree (`git -C <repo> worktree add ~/fv-work/<target>/wt <sync-commit>`), and keep them as patch files in the work directory. Remove the worktree when the phase ends.
- Do not fix a bug that you find. Report it. A fix is the user's decision, and it goes in a separate change.

## Never weaken a property to make it pass

- A property is a promise the code makes to its users. Change one only when evidence shows the promise is different from what you wrote: a doc comment, a test, a design doc, or the user's own words. Cite the evidence in `triage.md`, keep the old and new wording, and list the change in the report.
- Never shrink bounds, add constraints, or remove fault actions to make a violation go away. When a spec change is needed, it must come from the code (case B), and you must cite the code.

## Every check must be able to fail

- A property that you have never seen fail proves nothing. In phase 3, show that each property fails on a spec mutation that matches a plausible break in the code.
- A trace check must reject a corrupted trace.
- A reproduction must show the bad outcome on purpose, and show that it does not happen in the normal run.

## Be true to the code

- Every action in the spec maps to code that a reviewer can open (file:line at the sync commit). What the spec treats as one atomic step is atomic in the code: under one lock, inside one handler, or with no await, send, or disk write in between. Write down why.
- Use the code's names for nodes, messages, states, and fields.
- Model the environment (network, disk, crashes, clocks) as nondeterministic actions, and state each assumption in plain words.

## Findings stay findings, and their status is honest

Each finding has exactly one status:

- **CONFIRMED**: reproduced on the real software, with the output saved in `repro/`.
- **MODEL-ONLY**: the spec violates the property and every step looks possible in the code, but it has not been reproduced yet. Say why.
- **REFUTED**: replay showed that a step cannot happen in the code. The model was wrong, it has been fixed, and the finding is not a bug.

Never call a MODEL-ONLY finding a bug without that label.

## Do not overstate the scope

- A pass covers this spec, at these bounds, under these assumptions. Say all three each time, along with what the model leaves out.
- A timeout or a simulation run proves nothing exhaustive. Say so.
- At L1, say that the model's match to the code rests on reading, not on running.

## Be readable without the tool

- State each property and its harm in one plain sentence each.
- Tell a counterexample as a short numbered list of steps in the code's words, not as a TLA+ state dump.

## Cheap to rerun

- One command (`run.sh`), pinned tool versions, and a time budget short enough that the next person will rerun it on each relevant change.
- Record the sync commit and the coverage map, so the next agent can tell when the verification has gone stale.

## Ask only what you cannot observe

Answer from the code, the tests, the docs, and the history. Ask the user only for intent: which promise matters, which behavior is intended, and which environment assumptions hold in production. Ask once, with a concrete proposal they can accept or correct.
