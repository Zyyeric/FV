# Phase 7: Report

Explain the result to someone who must decide what to do and has never read the spec. Do not change product code. Offer a fix only as a suggestion, for the user to make in a separate change.

## Steps

1. Fill `report.md` from `templates/report.md`.
2. Write `run.sh`. It reruns, in order: sany; MC.cfg (expect PASS, or only the known C findings); W.cfg (expect every witness reached); each Mut_* (expect VIOLATION); each corrupted trace at L2 (expect REJECTED); each scenario trace at L2 (expect ACCEPTED); and each Hunt_* config. It prints one line per check, saying whether the check behaved as expected, and exits non-zero on any surprise. Run it once, and confirm that it finishes within the budget.
3. Update `manifest.md`: the status of each phase, the sync commit, the coverage map, and the date.
4. In chat, give the user the summary section of the report and the path to the full report. If pstack's `/statechart` is available, offer a chart of a finding's path.

## Rules for the wording

- Lead with the findings, ordered by harm: CONFIRMED first, then MODEL-ONLY, then the properties that passed.
- Tell each counterexample as numbered steps in the code's words. Put the TLA+ trace in an appendix.
- Give each pass its scope: "holds for 3 nodes, 2 crashes, every interleaving (1.2M states)", or "no violation in 30 min of random runs, which is not exhaustive".
- List every case A change, meaning a property that was rewritten, with its evidence, so that the user can reject it.
- Say what the model leaves out, and at L1, that the match between model and code rests on reading the code.
