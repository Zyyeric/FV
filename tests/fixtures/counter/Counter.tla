---- MODULE Counter ----
EXTENDS Integers
VARIABLES value, last
vars == <<value, last>>
Init == /\ value = 0
        /\ last = "Init"
\* Source annotations are generated with the fixture repository's real commit by e2e.py.
Increment == /\ value < 2
             /\ value' = value + 1
             /\ last' = "Increment"
Decrement == /\ value > 0
             /\ value' = value - 1
             /\ last' = "Decrement"
Next == Increment \/ Decrement
Spec == Init /\ [][Next]_vars
Safe == value \in 0..2
Witness_Increment == last # "Increment"
Witness_Decrement == last # "Decrement"
====
