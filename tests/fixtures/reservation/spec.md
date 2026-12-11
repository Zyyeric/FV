# Reservation fixture

Once B obtains the slot, it keeps it for the rest of this bounded case (`KeepsB`).
One slot, two grants, one queued callback, no expiry of B. The incident report
contains a successful grant to B and a later empty lookup. Timer events are unknown.

`reservation.py` implements the four model actions as serial calls through the
allocator and timer. `release_a` completes cancellation before returning the slot.
The queued callback can run between calls. Both timer configurations use the same
allocator and the same property.

The case covers the queued timer, cancellation, reassignment, delivery, and
the later lookup. In the non-draining configuration, a pending callback for
A can run after B's grant. The old callback writes `free` without checking
the current owner. This breaks `KeepsB` before the lookup observes the loss.
With draining enabled the real callback cannot take that path. The separate
`ConditionalLoss` controls supply the loss directly, either by a write or in
the initial state. They test how FV reports an assumed origin.
