# Phase 6: Replay on the real software

A counterexample is a claim about the model. This phase turns it into a claim about the code. Assume that the model is wrong until a real run shows the bug.

## Steps, for each finding F<n>

1. **Translate.** Rewrite the counterexample as numbered steps in the code's words, one per action, using `mapping.md`. For example: "1. n1 is primary at epoch 3. 2. The network between n1 and {n2, n3} drops. 3. n2 wins the election at epoch 4. 4. A client write reaches n1, and n1 acknowledges it." Next to each step, write the code path that performs it and what forces it to happen at that moment.
2. **Look for the impossible step.** Before running anything, check each step's preconditions in the code at the sync commit. If one cannot hold, mark the finding REFUTED, fix the spec (case B, cite the code), and go back to phase 3.
3. **Drive the real system.** In a scratch worktree (see principles.md), write the smallest reproduction that forces the order: the repo's test framework, fault injection, test hooks, controlled scheduling, or a deliberate delay at the step boundary. Put any hook you add to product code in the worktree only, and save it as `repro/F<n>/hooks.patch`. Wrap every run in a time limit.
4. **Show both sides.** Run the reproduction with the faulty order and save the output that shows the bad outcome. Then run it without the forced order, or with the protection the property depends on, and show that the bad outcome does not appear. A reproduction that "fails" for an unrelated reason is not a confirmation.
5. **Set the status.**
   - **CONFIRMED**: the bad outcome happened on the real software. Save the script, the output, and the commit in `repro/F<n>/`.
   - **REFUTED**: a step cannot happen. Fix the spec, then rerun phase 3, and rerun phase 4 at L2.
   - **MODEL-ONLY**: you could not force the order (for example, the timing cannot be controlled, or the environment is not available locally). Write exactly what blocked you and what would settle it.

## Rules

- Do not fix the bug. Do not commit the reproduction to the product. Remove the worktree when you are done.
- Do not retry a flaky reproduction until it passes. Report how often it showed the bug, out of how many runs.

## Exit check

Every finding has one status with its evidence in `repro/F<n>/` or `triage.md`, and the worktree is removed.
