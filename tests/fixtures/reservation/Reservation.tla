---- MODULE Reservation ----
CONSTANT DrainOnCancel
VARIABLES owner, queued, grantedB
vars == <<owner, queued, grantedB>>

Init == /\ owner = "A" /\ queued = FALSE /\ grantedB = FALSE
QueueA == /\ owner = "A" /\ ~queued /\ queued' = TRUE
          /\ UNCHANGED <<owner, grantedB>>
\* release_a calls timer.cancel before making the slot available for reuse.
ReleaseA == /\ owner = "A" /\ owner' = "free"
            /\ queued' = IF DrainOnCancel THEN FALSE ELSE queued
            /\ UNCHANGED grantedB
GrantB == /\ owner = "free" /\ ~grantedB /\ owner' = "B" /\ grantedB' = TRUE
          /\ UNCHANGED queued
\* An already queued A callback releases by slot identity.
DeliverA == /\ queued /\ queued' = FALSE /\ owner' = "free"
            /\ UNCHANGED grantedB
Next == QueueA \/ ReleaseA \/ GrantB \/ DeliverA
KeepsB == grantedB => owner = "B"
====
