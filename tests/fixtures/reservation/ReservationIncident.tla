---- MODULE ReservationIncident ----
EXTENDS Reservation
VARIABLE seen

\* The case records a successful grant and a later empty lookup.
\* Timer operations between these observations are unobserved.
CaseFacts == {"grant", "empty"}
CaseAfter == [f \in CaseFacts |-> IF f = "empty" THEN {"grant"} ELSE {}]
Independent == [f \in CaseFacts |-> {}]
Visible == {f \in CaseFacts : IF f = "grant" THEN owner = "B" ELSE owner = "free"}
Observer == INSTANCE IncidentSearch WITH Facts <- CaseFacts, After <- CaseAfter,
                                         matched <- seen, observed <- Visible
IncidentInit == Init /\ Observer!ObserveInit
IncidentNext == Next /\ Observer!ObserveNext
NoIncidentMatch == Observer!NoIncidentMatch
====
