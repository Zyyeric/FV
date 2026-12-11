# Diagnose an observed failure

Invoke `/fv diagnose: <observed symptom>`. A failure description alone can start
a case. Run these skills in order, reading each file when entering its stage.

1. [Evidence collection](../skills/evidence-collection/SKILL.md) records observations, sources, inferences and unknowns.
2. [Failure formalization](../skills/failure-formalization/SKILL.md) defines the symptom and the correctness obligations that could fail before it becomes visible.
3. [Causal dependency analysis](../skills/causal-dependency-analysis/SKILL.md) traces competing explanations through caller/callee contracts and identifies what would distinguish them.
4. [Reference model construction and adaptation](../skills/formal-modeling/SKILL.md) models the origin as well as the consequences, checks conformance and obtains user approval for the causal scope before search.
5. [Evidence-constrained model checking](../skills/evidence-constrained-model-checking/SKILL.md) finds evidence-compatible witnesses and locates the first reviewed contract violation on each witness.
6. [Iterative search and refinement](../skills/diagnosis-refinement/SKILL.md) investigates witnesses, revisits earlier stages and compares alternative mechanisms.
7. [Root cause analysis](../skills/root-cause-analysis/SKILL.md) classifies each mechanism by the evidence tying it to the actual incident.

Keep the evidence and formal objective in a short case note under `.fv/<project>/`.
Declare the note and evidence used by the search in `manifest.inputs`. Track the
current stage, run results and conclusions in the case report, outside those inputs.
On resume, start at the earliest stage affected by new evidence or changed code.

The root cause report must explain why the first divergence is incorrect, how a
reachable operation produced it, and how its effects reached the observed symptom.
If an assumed or already-bad state has an unexplained origin, record which
part of the chain is established and headline the case **Cause not diagnosed**.
