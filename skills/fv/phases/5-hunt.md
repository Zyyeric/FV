# Phase 5: Hunt

The spec has survived phase 3 (and phase 4 at L2), so a violation now is much more likely to be a real bug. Push the spec into the corners where bugs hide.

## Steps

1. **Hunt configs.** Write `spec/Hunt_<Scenario>.cfg` files aimed at the brief's risks: more crashes, more concurrent clients, more message reorderings, longer retry chains, a crash at each step of a two-phase change. Raise the bounds compared with MC.cfg. Never lower them, because the bounds decide which interleavings can happen. Add a SYMMETRY set for interchangeable nodes only for safety properties, and say so.
2. **Exhaustive first.** Run `fv-tlc check spec/MC.tla spec/Hunt_<S>.cfg --minutes <budget>`.
   - PASS means exhaustive at these bounds. Record the state count and depth.
   - TIMEOUT means it is not exhaustive. Record how far it got.
3. **Deep second.** If the run timed out, or the depth is shallow next to the length of the risky scenarios (for example under 25), run `fv-tlc simulate ... --depth <2–4× the scenario length> --minutes <budget>`. Simulation reaches deep states that BFS cannot, but it proves nothing exhaustive, and the report must say so.
4. **Triage each violation** exactly as in phase 3, step 5. A violation that turns out to be case B means the spec was still wrong. Fix it, log it, and rerun phase 3 before you continue hunting.
5. **Liveness.** Check liveness properties with `PROPERTY` in an exhaustive run at small bounds. TLC's simulation mode does not check them reliably. Name the fairness assumptions each one depends on.

## Output

A row in `triage.md` and a counterexample for each finding, and a coverage table for the report: config, bounds, mode, states, depth, and verdict.

## Exit check

- Every hunt config has a recorded verdict.
- Every violation has a case.
- Every C finding is listed as F<n> with status MODEL-ONLY, ready for phase 6.
