---- MODULE IncidentSearch ----
\* Facts includes the reported symptom. After[f] names facts observed strictly
\* before f. Use acyclic edges justified by the evidence. The case supplies
\* the subset observed in each state, including states after the symptom.
CONSTANTS Facts, After
VARIABLES matched, observed
ASSUME /\ Facts # {}
       /\ After \in [Facts -> SUBSET Facts]

Record(previous, current) ==
    previous \cup {f \in current \cap Facts : After[f] \subseteq previous}

ObserveInit == matched = Record({}, observed)
ObserveNext == matched' = Record(matched, observed')
NoIncidentMatch == matched # Facts
====
