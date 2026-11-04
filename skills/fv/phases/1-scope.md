# Phase 1: Scope

Decide what to verify before you write any TLA+. The properties decide what the spec needs, and a spec written without them grows as large as the code.

## Steps

1. **Pin the code.** Record the repo path and `git rev-parse HEAD` as the sync commit. Every file:line from here on refers to that commit.
2. **Find the promise.** Start from what the user named. If they named nothing, look for a promise where a break harms users and tests rarely reach the breaking case. Typical ones are no lost acknowledged writes, a single leader or primary per epoch, no use after release, exactly-once effects across retries, and progress after failover. Pick the most important one, not the easiest to verify.
3. **Read the evidence.** Read the code paths, design docs, comments, tests, and the incident and bug history around the target. Past bugs show where interleavings bite.
4. **Write the properties.** Each property gets:
   - one plain sentence, such as "A write that the client saw acknowledged is never lost";
   - the harm if it breaks, in one sentence;
   - its kind: safety (nothing bad ever happens) or liveness (something good eventually happens). Liveness needs fairness assumptions, so name them.
   - its evidence: where the code or docs make this promise.
5. **Draw the boundary.** List what is inside the model (the protocol logic) and what is environment (network, disk, crashes, timers, other services). For each environment part, write the assumed behavior, such as "messages may be lost, duplicated, or reordered" or "a crash loses everything not fsynced".
6. **Choose the level.** Use L1 or L2 according to SKILL.md, and give the reason. For L2, confirm that the repo builds and that a scenario test can run locally. Write down the command.
7. **Set the bounds and budget.** Set the starting constants (for example 3 nodes, 2 values, at most 2 crashes) and the time budget for `run.sh`.

## Ask the user once

Present the target, the properties, the environment assumptions, and the level as a proposal. Ask them to correct only what you could not see in the code, such as intent and production assumptions. Do not continue on a property the user has not accepted.

## Output

- `brief.md`: the target, the properties (sentence, harm, kind, evidence), the boundary and assumptions, and what is out of scope.
- `manifest.md`: filled from `templates/manifest.md` with the repo, sync commit, level, bounds, and budget.

## Exit check

- Every property has a plain sentence, a harm, a kind, and evidence.
- The user has accepted the properties and assumptions.
- The sync commit is recorded.
