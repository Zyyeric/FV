---- MODULE Mutant ----
EXTENDS Counter
BadIncrement == /\ value <= 2
                /\ value' = value + 1
                /\ last' = "Increment"
MutantNext == BadIncrement \/ Decrement
====
