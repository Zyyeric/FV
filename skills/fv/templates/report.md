# <target>: verification report

<repo> at <sync commit>, L1 | L2, <date>

## Findings (most harmful first)

### F1: <title> (CONFIRMED | MODEL-ONLY | REFUTED)
- Broken: <property sentence>. Harm: <one sentence>.
- Steps: 1. <in the code's words> (`file:line`) 2. …
- Evidence: <repro/F1 output, or the blocker>
- Fix idea (not applied): <one line>

## Passed

| Property | Config | Bounds | Mode (check = exhaustive, simulate = not) | States | Verdict |
|---|---|---|---|---|---|

## Trust

- Sanity (stage 3): <every action taken; witnesses reached; mutants that failed>. L2 traces: <n accepted; corrupted traces rejected>.
- Diff against accepted/: <changes with reasons, or none>.
- Not modeled: <list>. Assumptions: <list>.
- Rerun: `verify-<area>`.
