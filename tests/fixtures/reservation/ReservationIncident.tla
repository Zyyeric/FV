---- MODULE ReservationIncident ----
EXTENDS Reservation
VARIABLES seen, emptyLookup

\* The case records a successful grant and a later empty lookup.
\* Timer operations between these observations are unobserved.
CaseFacts == {"grant", "empty"}
CaseAfter == [f \in CaseFacts |-> IF f = "empty" THEN {"grant"} ELSE {}]
Independent == [f \in CaseFacts |-> {}]
Visible == {f \in CaseFacts : IF f = "grant" THEN owner = "B" ELSE emptyLookup}
Observer == INSTANCE IncidentSearch WITH Facts <- CaseFacts, After <- CaseAfter,
                                         matched <- seen, observed <- Visible
IncidentInit == Init /\ emptyLookup = FALSE /\ Observer!ObserveInit
SystemStep == Next /\ emptyLookup' = FALSE /\ Observer!ObserveNext
ReadEmpty == /\ owner = "free" /\ ~emptyLookup /\ emptyLookup' = TRUE
             /\ UNCHANGED vars /\ Observer!ObserveNext
IncidentNext == SystemStep \/ ReadEmpty
NoIncidentMatch == Observer!NoIncidentMatch

\* TLC evaluates the contract on the witness without changing the search.
CaseView == [owner |-> owner, queued |-> queued, grantedB |-> grantedB,
             seen |-> seen, emptyLookup |-> emptyLookup, fvContracts |-> [KeepsB |-> KeepsB]]
====
