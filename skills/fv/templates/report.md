# <target>: verification report

<repo> at <sync commit>, L1 | L2, <date>

## Findings (most harmful first)

### F1: <title> (CONFIRMED | MODEL-ONLY | REFUTED)
- Broken: <property sentence>. Harm: <one sentence>.
- Steps: 1. <in the code's words> (`file:line`) 2. …
- Evidence: <repro/F1 output, or the blocker>
- Fix idea (not applied): <one line>

## Passed

| Property | Bounds | Mode | States | Verdict |
|---|---|---|---|---|

## Trust

- Sanity: <actions, witnesses, mutations>. L2 traces: <accepted / rejected>.
- Diff against accepted/: <changes with reasons, or none>.
- Not modeled: <list>. Assumptions: <list>.
- Rerun: `verify-<area>`.
