---- MODULE ConditionalLoss ----
EXTENDS ReservationIncident

\* Negative control: this invented action supplies the loss directly.
AssumeLoss == /\ owner = "B" /\ owner' = "free" /\ UNCHANGED <<queued, grantedB>>
              /\ emptyLookup' = FALSE /\ Observer!ObserveNext
ConditionalNext == IncidentNext \/ AssumeLoss

\* Another conditional case starts after the reported grant, with the slot already lost.
AlreadyLost == /\ grantedB = TRUE /\ owner = "free" /\ queued = FALSE
               /\ emptyLookup = FALSE /\ seen = {"grant"}
====
